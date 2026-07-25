from aiogram import Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import User
from app.i18n import t
from app.keyboards import hello_kb

router = Router(name="start")


@router.message(Command("app"))
async def cmd_app(message: Message, user: User) -> None:
    if not settings.mini_app_url:
        await message.answer(t("app_disabled", user.ui_lang))
        return
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t("app_open", user.ui_lang),
                    web_app=WebAppInfo(url=settings.mini_app_url),
                )
            ]
        ]
    )
    await message.answer(t("app_text", user.ui_lang), reply_markup=kb)


@router.message(CommandStart())
async def cmd_start(
    message: Message, command: CommandObject, user: User, session: AsyncSession
) -> None:
    """Start talking immediately — no language menu, no level quiz.

    The interface language comes from the Telegram client and the level is
    detected silently from the first few messages (see the tutor's
    `level_estimate`), so the student's very first action is a conversation.
    """
    # Capture the /start deep-link payload once (e.g. t.me/RuslyAI_bot?start=instagram)
    # for conversion attribution.
    if command.args and not user.signup_source:
        user.signup_source = command.args[:32]
        await session.commit()

    name = user.first_name or message.from_user.first_name or "друг"
    text = t("greeting", user.ui_lang, name=name)
    kb = hello_kb(user.ui_lang)

    if settings.start_photo:
        try:
            await message.answer_photo(settings.start_photo, caption=text, reply_markup=kb)
            return
        except Exception:  # bad file_id / unreachable URL — greet with text instead
            pass
    await message.answer(text, reply_markup=kb)
