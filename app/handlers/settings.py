from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import User, clear_history
from app.i18n import t
from app.keyboards import lang_kb, level_kb, persona_kb, settings_kb
from app.prompts import LEVELS, PERSONAS

router = Router(name="settings")


def _settings_text(user: User) -> str:
    persona_label = PERSONAS.get(user.persona, PERSONAS["friend"]).get(user.ui_lang, user.persona)
    return t(
        "settings",
        user.ui_lang,
        level=user.level,
        persona=persona_label,
        voice=t("on" if user.voice_replies else "off", user.ui_lang),
    )


@router.message(Command("settings"))
async def cmd_settings(message: Message, user: User) -> None:
    await message.answer(_settings_text(user), reply_markup=settings_kb(user.ui_lang))


@router.callback_query(F.data == "settings:level")
async def choose_level(callback: CallbackQuery, user: User) -> None:
    await callback.message.edit_text(t("choose_level", user.ui_lang), reply_markup=level_kb())
    await callback.answer()


@router.callback_query(F.data.startswith("level:"))
async def set_level(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    """A hand-picked level wins over the tutor's silent estimate from then on."""
    level = callback.data.split(":", 1)[1]
    if level in LEVELS:
        user.level = level
        user.level_locked = True
        await session.commit()
    await callback.message.edit_text(_settings_text(user), reply_markup=settings_kb(user.ui_lang))
    await callback.answer(t("level_set", user.ui_lang, level=user.level).replace("<b>", "").replace("</b>", ""))


@router.callback_query(F.data == "settings:lang")
async def choose_lang(callback: CallbackQuery, user: User) -> None:
    await callback.message.edit_text(t("choose_lang", user.ui_lang), reply_markup=lang_kb())
    await callback.answer()


@router.callback_query(F.data.startswith("lang:"))
async def set_lang(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    lang = callback.data.split(":", 1)[1]
    if lang in ("uz", "ru"):
        user.ui_lang = lang
        await session.commit()
    await callback.message.edit_text(_settings_text(user), reply_markup=settings_kb(user.ui_lang))
    await callback.answer()


@router.callback_query(F.data == "settings:persona")
async def choose_persona(callback: CallbackQuery, user: User) -> None:
    await callback.message.edit_reply_markup(reply_markup=persona_kb(user.ui_lang))
    await callback.answer()


@router.callback_query(F.data.startswith("persona:"))
async def set_persona(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    user.persona = callback.data.split(":", 1)[1]
    await session.commit()
    await callback.message.edit_text(_settings_text(user), reply_markup=settings_kb(user.ui_lang))
    await callback.answer()


@router.callback_query(F.data == "settings:voice")
async def toggle_voice(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    user.voice_replies = not user.voice_replies
    await session.commit()
    await callback.message.edit_text(_settings_text(user), reply_markup=settings_kb(user.ui_lang))
    await callback.answer()


@router.callback_query(F.data == "settings:reset")
async def reset_chat(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    await clear_history(session, user.id)
    await callback.message.edit_text(t("reset_done", user.ui_lang))
    await callback.answer()
