"""Premium subscriptions paid by card in Uzbek som, via Telegram Payments.

Checkout runs through a local provider (Payme / Click / Uzum) connected in
@BotFather; PAYMENT_PROVIDER_TOKEN carries it. The student pays inside Telegram
with their UzCard/Humo card — no Stars, no external checkout page.

Adding another provider later means creating its own invoice for a plan id and
calling `db.credit_plan(session, user, plan)` on success — day-granting and
revenue accounting are shared.
"""
import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import User, credit_plan
from app.i18n import t
from app.keyboards import plans_kb
from app.plans import CURRENCY, Plan, plan_by_payload

log = logging.getLogger(__name__)
router = Router(name="payments")


async def _send_invoice(bot: Bot, chat_id: int, ui_lang: str, plan: Plan) -> None:
    title = t(f"plan_{plan.id}_title", ui_lang)
    await bot.send_invoice(
        chat_id=chat_id,
        title=title,
        description=t(f"plan_{plan.id}_desc", ui_lang),
        payload=plan.payload,
        provider_token=settings.payment_provider_token,
        currency=CURRENCY,
        prices=[LabeledPrice(label=title, amount=plan.amount)],
    )


@router.message(Command("premium"))
async def cmd_premium(message: Message, user: User) -> None:
    if user.is_premium:
        await message.answer(
            t("premium_active", user.ui_lang, date=user.premium_until.strftime("%d.%m.%Y"))
        )
        return
    await message.answer(t("choose_plan", user.ui_lang), reply_markup=plans_kb(user.ui_lang))


@router.callback_query(F.data.startswith("buy:"))
async def buy_plan(callback: CallbackQuery, bot: Bot, user: User) -> None:
    from app.plans import PLANS

    plan = PLANS.get(callback.data.split(":", 1)[1])
    if plan is None:
        await callback.answer()
        return
    # Without a provider token Telegram rejects the invoice outright, so say so
    # in the student's language rather than letting the tap die silently.
    if not settings.payments_enabled:
        log.error("PAYMENT_PROVIDER_TOKEN is not set — cannot invoice %s", plan.id)
        await callback.message.answer(t("payments_unavailable", user.ui_lang))
        await callback.answer()
        return
    await _send_invoice(bot, callback.message.chat.id, user.ui_lang, plan)
    await callback.answer()


@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery) -> None:
    # Only accept known plans.
    ok = plan_by_payload(query.invoice_payload) is not None
    await query.answer(ok=ok, error_message=None if ok else "This plan is no longer available.")


@router.message(F.successful_payment)
async def on_payment(message: Message, user: User, session: AsyncSession) -> None:
    plan = plan_by_payload(message.successful_payment.invoice_payload)
    if plan is None:
        return
    await credit_plan(session, user, plan)
    log.info("User %s paid %s so'm for plan %s", user.id, plan.uzs, plan.id)
    await message.answer(
        t("premium_thanks", user.ui_lang, date=user.premium_until.strftime("%d.%m.%Y"))
    )
