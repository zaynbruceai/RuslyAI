from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import User, get_stats
from app.i18n import t

router = Router(name="stats")


@router.message(Command("stats"))
async def cmd_stats(message: Message, user: User, session: AsyncSession) -> None:
    stats = await get_stats(session, user.id)
    premium = (
        user.premium_until.strftime("%d.%m.%Y") if user.is_premium else t("no", user.ui_lang)
    )
    await message.answer(
        t(
            "stats",
            user.ui_lang,
            messages=stats["messages"],
            streak=user.streak,
            words=stats["words"],
            premium=premium,
        )
    )
