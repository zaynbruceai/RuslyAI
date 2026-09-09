"""Database models and repository helpers (SQLAlchemy 2 async)."""
from __future__ import annotations

import datetime as dt
import logging

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
    inspect,
    literal,
    or_,
    select,
    text,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.config import settings

log = logging.getLogger(__name__)

engine = create_async_engine(settings.sqlalchemy_url)
SessionMaker = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)  # Telegram user id
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    ui_lang: Mapped[str] = mapped_column(String(8), default="uz")
    level: Mapped[str] = mapped_column(String(4), default="A1")
    # True once the student picks a level by hand — stops the silent auto-detection
    # (see services.tutor level_estimate) from overriding their choice.
    level_locked: Mapped[bool] = mapped_column(Boolean, default=False)
    persona: Mapped[str] = mapped_column(String(32), default="friend")
    voice_replies: Mapped[bool] = mapped_column(Boolean, default=True)
    premium_until: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    messages_used: Mapped[int] = mapped_column(Integer, default=0)  # lifetime, never resets
    streak: Mapped[int] = mapped_column(Integer, default=0)
    last_active: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    last_nudge: Mapped[dt.date | None] = mapped_column(Date, nullable=True)  # last re-engagement ping
    last_streak_celebrated: Mapped[int] = mapped_column(Integer, default=0)
    last_words_celebrated: Mapped[int] = mapped_column(Integer, default=0)
    # Fair-use voice metering
    voice_day: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    voice_count: Mapped[int] = mapped_column(Integer, default=0)
    # Growth / conversion analytics
    signup_source: Mapped[str | None] = mapped_column(String(32), nullable=True)  # e.g. "instagram"
    # Plan the student tapped and is now transferring money for; cleared once an
    # admin approves or rejects the receipt.
    pending_plan: Mapped[str | None] = mapped_column(String(16), nullable=True)
    first_paid_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    # Lifetime revenue from this user, in Uzbek som. BigInteger because som
    # amounts are large — a plain Integer overflows Postgres' int4 once the
    # summed revenue passes ~2.1 billion so'm (about 27 000 monthly plans).
    total_paid_uzs: Mapped[int] = mapped_column(BigInteger, default=0)
    # Legacy: Telegram Stars revenue from before the switch to som. Kept so the
    # historical numbers survive; nothing writes to it any more.
    total_paid_stars: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())

    @property
    def is_premium(self) -> bool:
        return self.premium_until is not None and self.premium_until > dt.datetime.utcnow()


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), index=True)
    role: Mapped[str] = mapped_column(String(12))  # "user" | "assistant"
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())


class SavedWord(Base):
    __tablename__ = "saved_words"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), index=True)
    word: Mapped[str] = mapped_column(String(128))
    translation: Mapped[str] = mapped_column(String(256))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())


class Turn(Base):
    """One exchange (student message → Rusly reply), kept so the buttons under a
    message can look their context back up later.

    Telegram callback data is limited to 64 bytes, so the Explain / Score / Text /
    Help buttons only carry this row's id; the heavy payloads (pronunciation
    scores, coaching tips, translations) are generated on first tap and cached
    here as JSON so a second tap is free.
    """

    __tablename__ = "turns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), index=True)
    user_text: Mapped[str] = mapped_column(Text)  # transcript for voice, typed text otherwise
    reply: Mapped[str] = mapped_column(Text)  # Rusly's Russian reply
    prompt: Mapped[str] = mapped_column(Text, default="")  # what Rusly said just before
    correction: Mapped[str] = mapped_column(Text, default="")
    explanation: Mapped[str] = mapped_column(Text, default="")
    is_voice: Mapped[bool] = mapped_column(Boolean, default=False)
    duration: Mapped[int] = mapped_column(Integer, default=0)  # voice length, seconds
    # Kept so "Score" can re-download the recording from Telegram on demand
    # instead of paying for pronunciation analysis on every voice message.
    voice_file_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    score_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    coach_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    translation: Mapped[str | None] = mapped_column(Text, nullable=True)  # reply in ui_lang
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())


class WordDef(Base):
    """Dictionary cache for tap-a-word lookups in the Mini App.

    Definitions are level-independent, so one row per (word, ui_lang) serves every
    student and keeps the tap instant after the first lookup.
    """

    __tablename__ = "word_defs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    word: Mapped[str] = mapped_column(String(128), index=True)
    ui_lang: Mapped[str] = mapped_column(String(8))
    payload: Mapped[str] = mapped_column(Text)  # JSON from services.coach.define_word
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())


# Streak lengths (days) and vocabulary counts worth celebrating.
STREAK_MILESTONES = {3, 7, 14, 30, 50, 100, 200, 365}
WORD_MILESTONES = [10, 25, 50, 100, 200, 350, 500, 1000]


# Columns added to `users` after the first release, as (type, default). The DDL is
# compiled per dialect at run time rather than hand-written, because the two
# backends disagree on the details — a boolean default has to render as FALSE on
# Postgres and 0 on SQLite, and getting it wrong aborts the whole migration
# transaction and with it the bot's startup.
USER_COLUMN_ADDITIONS: list[tuple[str, object, object]] = [
    ("last_nudge", Date(), None),
    ("last_streak_celebrated", Integer(), 0),
    ("last_words_celebrated", Integer(), 0),
    ("voice_day", Date(), None),
    ("voice_count", Integer(), 0),
    ("signup_source", String(32), None),
    ("first_paid_at", DateTime(), None),
    ("total_paid_stars", Integer(), 0),
    ("level_locked", Boolean(), False),
    ("total_paid_uzs", BigInteger(), 0),
    ("pending_plan", String(16), None),
]


def _add_column_ddl(dialect, name: str, type_, default) -> str:
    """ALTER TABLE statement for one added column, in this dialect's spelling."""
    ddl = f"ALTER TABLE users ADD COLUMN {name} {type_.compile(dialect=dialect)}"
    if default is not None:
        rendered = literal(default).compile(
            dialect=dialect, compile_kwargs={"literal_binds": True}
        )
        ddl += f" DEFAULT {rendered}"
    return ddl


def _migrate(conn) -> None:
    """Add columns introduced after the first release (SQLite/Postgres safe)."""
    existing = {c["name"] for c in inspect(conn).get_columns("users")}
    for name, type_, default in USER_COLUMN_ADDITIONS:
        if name in existing:
            continue
        statement = _add_column_ddl(conn.dialect, name, type_, default)
        log.info("Migrating: %s", statement)
        conn.execute(text(statement))


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_migrate)


# ---------------------------------------------------------------- repository


def _guess_ui_lang(language_code: str | None) -> str:
    """Interface language from the Telegram client, so nobody is asked to pick one.

    Audience is Uzbek speakers learning Russian; many of them run Telegram in
    Russian, so only an explicit Russian client gets the Russian UI.
    """
    return "ru" if (language_code or "").lower().startswith("ru") else "uz"


async def get_or_create_user(session: AsyncSession, tg_user) -> User:
    user = await session.get(User, tg_user.id)
    if user is None:
        user = User(
            id=tg_user.id,
            username=tg_user.username,
            first_name=tg_user.first_name,
            ui_lang=_guess_ui_lang(getattr(tg_user, "language_code", None)),
        )
        session.add(user)

    today = dt.date.today()
    if user.last_active != today:
        if user.last_active == today - dt.timedelta(days=1):
            user.streak += 1
        else:
            user.streak = 1
        user.last_active = today

    await session.commit()
    return user


async def grant_premium(session: AsyncSession, user_id: int, days: int) -> User | None:
    """Give (or extend) Premium for a user. Returns the user, or None if not found."""
    user = await session.get(User, user_id)
    if user is None:
        return None
    now = dt.datetime.utcnow()
    base = user.premium_until if (user.premium_until and user.premium_until > now) else now
    user.premium_until = base + dt.timedelta(days=days)
    await session.commit()
    return user


async def credit_plan(session: AsyncSession, user: User, plan) -> None:
    """Apply a purchased plan (any payment provider): extend premium by plan.days
    and record revenue for conversion analytics. `plan` is any object exposing
    `.days` and `.uzs` (see app.plans.Plan)."""
    now = dt.datetime.utcnow()
    base = user.premium_until if (user.premium_until and user.premium_until > now) else now
    user.premium_until = base + dt.timedelta(days=plan.days)
    if user.first_paid_at is None:
        user.first_paid_at = now
    user.total_paid_uzs = (user.total_paid_uzs or 0) + plan.uzs
    await session.commit()


async def check_and_increment_voice(session: AsyncSession, user: User, cap: int) -> bool:
    """Fair-use meter for voice messages. Returns True (and counts it) if under the
    daily cap; False if the cap is hit. Text messages are never metered."""
    today = dt.date.today()
    if user.voice_day != today:
        user.voice_day = today
        user.voice_count = 0
    if (user.voice_count or 0) >= cap:
        return False
    user.voice_count = (user.voice_count or 0) + 1
    await session.commit()
    return True


async def get_admin_stats(session: AsyncSession) -> dict:
    now = dt.datetime.utcnow()
    today = dt.date.today()

    def _count(*where):
        return select(func.count()).select_from(User).where(*where)

    total = (await session.execute(select(func.count()).select_from(User))).scalar_one()
    onboarded = (await session.execute(_count(User.messages_used > 0))).scalar_one()
    paid = (await session.execute(_count(User.first_paid_at.is_not(None)))).scalar_one()
    premium_now = (
        await session.execute(_count(User.premium_until.is_not(None), User.premium_until > now))
    ).scalar_one()
    active_today = (await session.execute(_count(User.last_active == today))).scalar_one()
    total_uzs = (
        await session.execute(select(func.coalesce(func.sum(User.total_paid_uzs), 0)))
    ).scalar_one()
    rows = (
        await session.execute(
            select(User.signup_source, func.count())
            .where(User.first_paid_at.is_not(None))
            .group_by(User.signup_source)
        )
    ).all()
    by_source = {(src or "direct"): cnt for src, cnt in rows}
    return {
        "total": total,
        "onboarded": onboarded,
        "paid": paid,
        "premium_now": premium_now,
        "active_today": active_today,
        "total_uzs": total_uzs,
        "by_source": by_source,
    }


async def add_message(session: AsyncSession, user_id: int, role: str, content: str) -> None:
    session.add(ChatMessage(user_id=user_id, role=role, content=content))
    await session.commit()


async def get_history(session: AsyncSession, user_id: int, limit: int) -> list[ChatMessage]:
    rows = (
        await session.execute(
            select(ChatMessage)
            .where(ChatMessage.user_id == user_id)
            .order_by(ChatMessage.id.desc())
            .limit(limit)
        )
    ).scalars().all()
    return list(reversed(rows))


async def clear_history(session: AsyncSession, user_id: int) -> None:
    for row in (
        await session.execute(select(ChatMessage).where(ChatMessage.user_id == user_id))
    ).scalars():
        await session.delete(row)
    await session.commit()


async def increment_messages_used(session: AsyncSession, user: User) -> None:
    user.messages_used += 1
    await session.commit()


async def save_words(session: AsyncSession, user_id: int, words: list[dict]) -> int:
    existing = {
        w.lower()
        for w in (
            await session.execute(select(SavedWord.word).where(SavedWord.user_id == user_id))
        ).scalars()
    }
    added = 0
    for item in words:
        word = (item.get("word") or "").strip()
        translation = (item.get("translation") or "").strip()
        if word and translation and word.lower() not in existing:
            session.add(SavedWord(user_id=user_id, word=word, translation=translation))
            existing.add(word.lower())
            added += 1
    if added:
        await session.commit()
    return added


async def save_turn(
    session: AsyncSession,
    user_id: int,
    user_text: str,
    reply: str,
    correction: str,
    explanation: str,
    is_voice: bool,
    duration: int = 0,
    voice_file_id: str | None = None,
    prompt: str = "",
) -> Turn:
    turn = Turn(
        user_id=user_id,
        user_text=user_text,
        reply=reply,
        prompt=prompt,
        correction=correction,
        explanation=explanation,
        is_voice=is_voice,
        duration=duration,
        voice_file_id=voice_file_id,
    )
    session.add(turn)
    await session.commit()
    return turn


async def get_turn(session: AsyncSession, turn_id: int, user_id: int) -> Turn | None:
    """Fetch a turn, but only if it belongs to this user (the id comes from a
    client-supplied button / query string, so ownership must be re-checked)."""
    turn = await session.get(Turn, turn_id)
    return turn if turn is not None and turn.user_id == user_id else None


async def set_turn_field(session: AsyncSession, turn: Turn, field: str, value: str) -> None:
    setattr(turn, field, value)
    await session.commit()


async def get_cached_def(session: AsyncSession, word: str, ui_lang: str) -> str | None:
    return (
        await session.execute(
            select(WordDef.payload)
            .where(func.lower(WordDef.word) == word.lower(), WordDef.ui_lang == ui_lang)
            .limit(1)
        )
    ).scalar_one_or_none()


async def cache_def(session: AsyncSession, word: str, ui_lang: str, payload: str) -> None:
    session.add(WordDef(word=word, ui_lang=ui_lang, payload=payload))
    await session.commit()


async def get_words(session: AsyncSession, user_id: int, limit: int = 30) -> list[SavedWord]:
    return list(
        (
            await session.execute(
                select(SavedWord)
                .where(SavedWord.user_id == user_id)
                .order_by(SavedWord.id.desc())
                .limit(limit)
            )
        ).scalars()
    )


async def count_words(session: AsyncSession, user_id: int) -> int:
    return (
        await session.execute(
            select(func.count()).select_from(SavedWord).where(SavedWord.user_id == user_id)
        )
    ).scalar_one()


async def check_streak_milestone(session: AsyncSession, user: User) -> int | None:
    """Return the streak value if a not-yet-celebrated milestone was just reached."""
    if user.streak in STREAK_MILESTONES and user.streak != user.last_streak_celebrated:
        user.last_streak_celebrated = user.streak
        await session.commit()
        return user.streak
    return None


async def check_words_milestone(session: AsyncSession, user: User) -> int | None:
    """Return the milestone count if the user just crossed a vocabulary milestone."""
    total = await count_words(session, user.id)
    reached = max((m for m in WORD_MILESTONES if m <= total), default=0)
    if reached and reached > user.last_words_celebrated:
        user.last_words_celebrated = reached
        await session.commit()
        return reached
    return None


async def get_users_to_nudge(session: AsyncSession, today: dt.date) -> list[User]:
    """Users active before but not today, and not already nudged today."""
    rows = (
        await session.execute(
            select(User).where(
                User.last_active.is_not(None),
                User.last_active < today,
                or_(User.last_nudge.is_(None), User.last_nudge < today),
            )
        )
    ).scalars().all()
    return list(rows)


async def mark_nudged(session: AsyncSession, users: list[User], today: dt.date) -> None:
    for user in users:
        user.last_nudge = today
    await session.commit()


async def get_stats(session: AsyncSession, user_id: int) -> dict:
    messages = (
        await session.execute(
            select(func.count())
            .select_from(ChatMessage)
            .where(ChatMessage.user_id == user_id, ChatMessage.role == "user")
        )
    ).scalar_one()
    words = (
        await session.execute(
            select(func.count()).select_from(SavedWord).where(SavedWord.user_id == user_id)
        )
    ).scalar_one()
    return {"messages": messages, "words": words}
