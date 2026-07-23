from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import User
from app.i18n import t
from app.keyboards import lang_kb, level_kb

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
    # Capture the /start deep-link payload once (e.g. t.me/RuslyAI_bot?start=instagram)
    # for conversion attribution.
    if command.args and not user.signup_source:
        user.signup_source = command.args[:32]
        await session.commit()
    await message.answer(t("choose_lang", user.ui_lang), reply_markup=lang_kb())


@router.callback_query(F.data.startswith("lang:"))
async def set_lang(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    user.ui_lang = callback.data.split(":", 1)[1]
    await session.commit()
    await callback.message.edit_text(t("choose_level", user.ui_lang), reply_markup=level_kb())
    await callback.answer()


@router.callback_query(F.data.startswith("level:"))
async def set_level(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    user.level = callback.data.split(":", 1)[1]
    await session.commit()
    await callback.message.edit_text(t("onboarded", user.ui_lang))
    await callback.answer(t("level_set", user.ui_lang, level=user.level).replace("<b>", "").replace("</b>", ""))
