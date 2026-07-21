import html

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import User, get_words
from app.i18n import t

router = Router(name="vocab")


@router.message(Command("words"))
async def cmd_words(message: Message, user: User, session: AsyncSession) -> None:
    words = await get_words(session, user.id)
    if not words:
        await message.answer(t("no_words", user.ui_lang))
        return
    lines = "\n".join(
        f"• <b>{html.escape(w.word)}</b> — <tg-spoiler>{html.escape(w.translation)}</tg-spoiler>"
        for w in words
    )
    await message.answer(f"{t('your_words', user.ui_lang)}\n\n{lines}")
