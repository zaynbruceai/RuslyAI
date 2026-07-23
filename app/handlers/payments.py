"""Premium subscriptions paid with Telegram Stars (XTR) — no payment provider needed.

Structured so local card providers (Payme / Click / Uzcard / Humo) can be added
later: they just create their own invoice for a plan id and call
`db.credit_plan(session, user, plan)` on success — the crediting logic is shared.
"""
from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import User, credit_plan
from app.i18n import t
from app.keyboards import plans_kb
from app.plans import Plan, plan_by_payload

router = Router(name="payments")


async def _send_invoice(bot: Bot, chat_id: int, ui_lang: str, plan: Plan) -> None:
    title = t(f"plan_{plan.id}_title", ui_lang)
    await bot.send_invoice(
        chat_id=chat_id,
        title=title,
        description=t(f"plan_{plan.id}_desc", ui_lang),
        payload=plan.payload,
        currency="XTR",
        prices=[LabeledPrice(label=title, amount=plan.stars)],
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
    await message.answer(
        t("premium_thanks", user.ui_lang, date=user.premium_until.strftime("%d.%m.%Y"))
    )
