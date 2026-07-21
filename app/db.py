"""Database models and repository helpers (SQLAlchemy 2 async)."""
from __future__ import annotations

import datetime as dt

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
    or_,
    select,
    text,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.config import settings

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
    persona: Mapped[str] = mapped_column(String(32), default="friend")
    voice_replies: Mapped[bool] = mapped_column(Boolean, default=True)
    premium_until: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    messages_used: Mapped[int] = mapped_column(Integer, default=0)  # lifetime, never resets
    streak: Mapped[int] = mapped_column(Integer, default=0)
    last_active: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    last_nudge: Mapped[dt.date | None] = mapped_column(Date, nullable=True)  # last re-engagement ping
    last_streak_celebrated: Mapped[int] = mapped_column(Integer, default=0)
    last_words_celebrated: Mapped[int] = mapped_column(Integer, default=0)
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


# Streak lengths (days) and vocabulary counts worth celebrating.
STREAK_MILESTONES = {3, 7, 14, 30, 50, 100, 200, 365}
WORD_MILESTONES = [10, 25, 50, 100, 200, 350, 500, 1000]


def _migrate(conn) -> None:
    """Add columns introduced after the first release (SQLite/Postgres safe)."""
    existing = {c["name"] for c in inspect(conn).get_columns("users")}
    additions = {
        "last_nudge": "DATE",
        "last_streak_celebrated": "INTEGER DEFAULT 0",
        "last_words_celebrated": "INTEGER DEFAULT 0",
    }
    for name, ddl in additions.items():
        if name not in existing:
            conn.execute(text(f"ALTER TABLE users ADD COLUMN {name} {ddl}"))


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_migrate)


# ---------------------------------------------------------------- repository


async def get_or_create_user(session: AsyncSession, tg_user) -> User:
    user = await session.get(User, tg_user.id)
    if user is None:
        user = User(id=tg_user.id, username=tg_user.username, first_name=tg_user.first_name)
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
