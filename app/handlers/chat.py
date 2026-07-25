"""The core loop, shaped like a real conversation.

A voice message in gets a voice message back (with "Text" to reveal the
transcript and "Help" if the student is stuck), while their own Russian comes
back marked up — the wrong word struck through, the fix in bold — with
"Explain" and "Score" underneath. Nothing else is asked of them.
"""
import html
import logging

from aiogram import Bot, F, Router
from aiogram.types import BufferedInputFile, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import (
    User,
    add_message,
    check_and_increment_voice,
    check_streak_milestone,
    check_words_milestone,
    get_history,
    increment_messages_used,
    save_turn,
    save_words,
)
from app.i18n import t
from app.keyboards import correction_kb, plans_kb, reply_kb
from app.prompts import LEVELS
from app.services.stt import transcribe
from app.services.tts import synthesize
from app.services.tutor import TutorReply, ask_tutor
from app.textdiff import correction_html

log = logging.getLogger(__name__)
router = Router(name="chat")

MAX_VOICE_SECONDS = 120


async def _check_limit(message: Message, user: User, session: AsyncSession) -> bool:
    if user.is_premium:
        return True
    if user.messages_used >= settings.free_total_messages:
        await message.answer(
            t("limit_reached", user.ui_lang, limit=settings.free_total_messages),
            reply_markup=plans_kb(user.ui_lang),
        )
        return False
    return True


async def _apply_level_estimate(
    session: AsyncSession, user: User, estimate: str
) -> None:
    """Silently follow the tutor's read of the student's level.

    This is what replaces the old "what's your level?" question at signup. A
    student who picks a level by hand in /settings locks it (`level_locked`).
    """
    if user.level_locked or estimate not in LEVELS or estimate == user.level:
        return
    user.level = estimate
    await session.commit()


async def _handle_turn(
    message: Message,
    bot: Bot,
    user: User,
    session: AsyncSession,
    user_text: str,
    is_voice: bool,
    voice_file_id: str | None = None,
    duration: int = 0,
) -> None:
    history = await get_history(session, user.id, settings.history_messages)

    try:
        reply = await ask_tutor(user, history, user_text)
    except Exception:
        log.exception("Tutor call failed for user %s", user.id)
        await message.answer(t("error", user.ui_lang))
        return

    if not reply.reply:
        # Nothing usable came back — say so rather than leaving the student with
        # a correction and silence where the conversation should be.
        log.warning("Empty tutor reply for user %s", user.id)
        await message.answer(t("error", user.ui_lang))
        return

    await add_message(session, user.id, "user", user_text)
    await add_message(session, user.id, "assistant", reply.reply)
    await increment_messages_used(session, user)
    if reply.new_words:
        await save_words(session, user.id, reply.new_words)
    await _apply_level_estimate(session, user, reply.level_estimate)

    turn = await save_turn(
        session,
        user_id=user.id,
        user_text=user_text,
        reply=reply.reply,
        # What Rusly said just before, so the Explain panel can show the exchange.
        prompt=next((m.content for m in reversed(history) if m.role == "assistant"), ""),
        correction=reply.correction,
        explanation=reply.explanation,
        is_voice=is_voice,
        duration=duration,
        voice_file_id=voice_file_id,
    )

    # 1) How they did.
    correction_text = _correction_message(user, user_text, reply, is_voice)
    if correction_text:
        await message.answer(
            correction_text,
            reply_markup=correction_kb(
                turn.id,
                user.ui_lang,
                with_score=is_voice,
                with_explain=bool(reply.correction),
            ),
        )

    # 2) What Rusly says back — voice for voice, text for text.
    await _send_reply(message, user, reply, turn.id, is_voice)

    await _celebrate_milestones(message, user, session)


def _correction_message(user: User, user_text: str, reply: TutorReply, is_voice: bool) -> str:
    """Marked-up sentence, or a short confirmation for flawless speech."""
    if reply.correction:
        text = f"💡 {correction_html(user_text, reply.correction)}"
        # With no Mini App configured there's nowhere for "Explain" to open, so
        # the explanation goes inline instead of being lost.
        if not settings.mini_app_url and reply.explanation:
            text += f"\n\n{html.escape(reply.explanation)}"
        return text
    if is_voice:
        # Voice always gets a message back so the scorecard has somewhere to live.
        return f"{t('no_mistakes', user.ui_lang)} <i>{html.escape(user_text)}</i>"
    return ""


async def _send_reply(
    message: Message, user: User, reply: TutorReply, turn_id: int, is_voice: bool
) -> None:
    """Voice in → voice out (transcript hidden behind "Text"), text in → text out."""
    if not reply.reply:
        return

    if is_voice and user.voice_replies:
        try:
            audio = await synthesize(reply.reply)
            ext = "mp3" if settings.tts_provider == "elevenlabs" else "ogg"
            await message.answer_voice(
                BufferedInputFile(audio, filename=f"rusly.{ext}"),
                reply_markup=reply_kb(turn_id, user.ui_lang, voice=True),
            )
            return
        except Exception:
            log.exception("TTS failed for user %s — sending text instead", user.id)

    await message.answer(
        html.escape(reply.reply) + _new_words_block(reply),
        reply_markup=reply_kb(turn_id, user.ui_lang, voice=False),
    )


def _new_words_block(reply: TutorReply) -> str:
    if not reply.new_words:
        return ""
    words = "\n".join(
        f"• {html.escape(w.get('word', ''))} — <tg-spoiler>{html.escape(w.get('translation', ''))}</tg-spoiler>"
        for w in reply.new_words
    )
    return f"\n\n📖\n{words}"


async def _celebrate_milestones(message: Message, user: User, session: AsyncSession) -> None:
    streak = await check_streak_milestone(session, user)
    if streak:
        await message.answer(t("streak_milestone", user.ui_lang, streak=streak))
    words = await check_words_milestone(session, user)
    if words:
        await message.answer(t("words_milestone", user.ui_lang, count=words))


@router.message(F.voice)
async def on_voice(message: Message, bot: Bot, user: User, session: AsyncSession) -> None:
    if message.voice.duration > MAX_VOICE_SECONDS:
        await message.answer(t("voice_too_long", user.ui_lang))
        return
    if not await _check_limit(message, user, session):
        return
    # Fair-use voice cap (protects API margins). Text stays unlimited.
    if not await check_and_increment_voice(session, user, settings.voice_daily_cap):
        await message.answer(t("voice_cap_reached", user.ui_lang, cap=settings.voice_daily_cap))
        return

    await bot.send_chat_action(message.chat.id, "record_voice")
    try:
        buffer = await bot.download(message.voice)
        transcript = await transcribe(buffer.read())
    except Exception:
        log.exception("Transcription failed for user %s", user.id)
        await message.answer(t("error", user.ui_lang))
        return

    if not transcript:
        await message.answer(t("error", user.ui_lang))
        return

    await _handle_turn(
        message,
        bot,
        user,
        session,
        transcript,
        is_voice=True,
        voice_file_id=message.voice.file_id,
        duration=message.voice.duration or 0,
    )


@router.message(F.text & ~F.text.startswith("/"))
async def on_text(message: Message, bot: Bot, user: User, session: AsyncSession) -> None:
    if not await _check_limit(message, user, session):
        return
    await bot.send_chat_action(message.chat.id, "typing")
    await _handle_turn(message, bot, user, session, message.text, is_voice=False)
