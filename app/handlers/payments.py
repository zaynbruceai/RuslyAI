"""Premium subscription paid with Telegram Stars (XTR) — no payment provider needed."""
import datetime as dt

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import User
from app.i18n import t

router = Router(name="payments")


async def _send_invoice(bot: Bot, chat_id: int, ui_lang: str) -> None:
    await bot.send_invoice(
        chat_id=chat_id,
        title=t("premium_title", ui_lang),
        description=t("premium_desc", ui_lang),
        payload="premium_30d",
        currency="XTR",
        prices=[LabeledPrice(label=t("premium_title", ui_lang), amount=settings.premium_price_stars)],
    )


@router.message(Command("premium"))
async def cmd_premium(message: Message, bot: Bot, user: User) -> None:
    if user.is_premium:
        await message.answer(
            t("premium_active", user.ui_lang, date=user.premium_until.strftime("%d.%m.%Y"))
        )
        return
    await _send_invoice(bot, message.chat.id, user.ui_lang)


@router.callback_query(F.data == "premium:buy")
async def buy_premium(callback: CallbackQuery, bot: Bot, user: User) -> None:
    await _send_invoice(bot, callback.message.chat.id, user.ui_lang)
    await callback.answer()


@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery) -> None:
    await query.answer(ok=True)


@router.message(F.successful_payment)
async def on_payment(message: Message, user: User, session: AsyncSession) -> None:
    # Only credit for the product we actually sell.
    if message.successful_payment.invoice_payload != "premium_30d":
        return
    now = dt.datetime.utcnow()
    base = user.premium_until if user.is_premium else now
    user.premium_until = base + dt.timedelta(days=settings.premium_days)
    await session.commit()
    await message.answer(
        t("premium_thanks", user.ui_lang, date=user.premium_until.strftime("%d.%m.%Y"))
    )
