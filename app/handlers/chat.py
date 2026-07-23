"""The core loop: text or voice in → tutor reply + correction out (+ voice)."""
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
    save_words,
)
from app.i18n import t
from app.keyboards import plans_kb, suggestions_kb
from app.services.stt import transcribe
from app.services.tts import synthesize
from app.services.tutor import TutorReply, ask_tutor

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


def _format_reply(reply: TutorReply, user: User, transcript: str | None = None) -> str:
    parts = []
    if transcript:
        parts.append(f"{t('you_said', user.ui_lang)}: <i>{html.escape(transcript)}</i>")
    if reply.correction:
        parts.append(f"{t('correction', user.ui_lang)}: <b>{html.escape(reply.correction)}</b>")
    if reply.explanation:
        parts.append(f"💡 {html.escape(reply.explanation)}")
    if parts:
        parts.append("")
    parts.append(html.escape(reply.reply))
    if reply.new_words:
        words = "\n".join(
            f"• {html.escape(w.get('word', ''))} — <tg-spoiler>{html.escape(w.get('translation', ''))}</tg-spoiler>"
            for w in reply.new_words
        )
        parts.append(f"\n📖\n{words}")
    return "\n".join(parts)


async def _handle_turn(
    message: Message,
    bot: Bot,
    user: User,
    session: AsyncSession,
    user_text: str,
    transcript: str | None,
    reply_with_voice: bool,
) -> None:
    history = await get_history(session, user.id, settings.history_messages)

    try:
        reply = await ask_tutor(user, history, user_text)
    except Exception:
        log.exception("Tutor call failed for user %s", user.id)
        await message.answer(t("error", user.ui_lang))
        return

    await add_message(session, user.id, "user", user_text)
    await add_message(session, user.id, "assistant", reply.reply)
    await increment_messages_used(session, user)
    if reply.new_words:
        await save_words(session, user.id, reply.new_words)

    await message.answer(
        _format_reply(reply, user, transcript),
        reply_markup=suggestions_kb(reply.suggestions),
    )

    if reply_with_voice and user.voice_replies and reply.reply:
        try:
            audio = await synthesize(reply.reply)
            ext = "mp3" if settings.tts_provider == "elevenlabs" else "ogg"
            await message.answer_voice(BufferedInputFile(audio, filename=f"rusly.{ext}"))
        except Exception:
            log.exception("TTS failed for user %s", user.id)

    await _celebrate_milestones(message, user, session)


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

    await _handle_turn(message, bot, user, session, transcript, transcript, reply_with_voice=True)


@router.message(F.text & ~F.text.startswith("/"))
async def on_text(message: Message, bot: Bot, user: User, session: AsyncSession) -> None:
    if not await _check_limit(message, user, session):
        return
    await bot.send_chat_action(message.chat.id, "typing")
    await _handle_turn(
        message, bot, user, session, message.text, transcript=None, reply_with_voice=False
    )
