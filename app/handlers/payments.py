"""Premium subscriptions, priced in Uzbek som.

Two rails, picked automatically from config:

1. Automatic — Telegram Payments with a local provider (Payme / Click / Uzum).
   Used as soon as PAYMENT_PROVIDER_TOKEN is set. Requires a registered YaTT/LLC,
   because Uzbek law makes acquirers settle into a business account.

2. Manual card transfer — the bootstrap rail, used while there is no merchant
   account. The student transfers to a personal card, sends the receipt as a
   photo, and an admin approves it with one tap. Same plans, same prices, same
   `credit_plan` call as a real payment; only the confirmation is human.

Switching from (2) to (1) later is one environment variable — nothing here or in
the plan catalog changes.
"""
import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import User, credit_plan
from app.i18n import t
from app.keyboards import plans_kb, receipt_review_kb
from app.plans import CURRENCY, PLANS, Plan, plan_by_payload

log = logging.getLogger(__name__)
router = Router(name="payments")


def _plan_title(plan: Plan, ui_lang: str) -> str:
    return t(f"plan_{plan.id}_title", ui_lang)


# --------------------------------------------------------------- entry points

@router.message(Command("premium"))
async def cmd_premium(message: Message, user: User) -> None:
    if user.is_premium:
        await message.answer(
            t("premium_active", user.ui_lang, date=user.premium_until.strftime("%d.%m.%Y"))
        )
        return
    await message.answer(t("choose_plan", user.ui_lang), reply_markup=plans_kb(user.ui_lang))


@router.callback_query(F.data.startswith("buy:"))
async def buy_plan(
    callback: CallbackQuery, bot: Bot, user: User, session: AsyncSession
) -> None:
    plan = PLANS.get(callback.data.split(":", 1)[1])
    if plan is None:
        await callback.answer()
        return

    if settings.payments_enabled:
        await _send_invoice(bot, callback.message.chat.id, user.ui_lang, plan)
    elif settings.manual_payment_enabled:
        await _send_card_instructions(callback.message, user, session, plan)
    else:
        log.error("No payment rail configured — cannot sell plan %s", plan.id)
        await callback.message.answer(t("payments_unavailable", user.ui_lang))
    await callback.answer()


# ------------------------------------------------- rail 1: Telegram Payments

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


@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery) -> None:
    ok = plan_by_payload(query.invoice_payload) is not None
    await query.answer(ok=ok, error_message=None if ok else "This plan is no longer available.")


@router.message(F.successful_payment)
async def on_payment(message: Message, user: User, session: AsyncSession) -> None:
    plan = plan_by_payload(message.successful_payment.invoice_payload)
    if plan is None:
        return
    await credit_plan(session, user, plan)
    log.info("User %s paid %s som for plan %s (card)", user.id, plan.uzs, plan.id)
    await message.answer(
        t("premium_thanks", user.ui_lang, date=user.premium_until.strftime("%d.%m.%Y"))
    )


# ------------------------------------------------ rail 2: manual card transfer

async def _send_card_instructions(
    message: Message, user: User, session: AsyncSession, plan: Plan
) -> None:
    """Show the card details and remember which plan this student is paying for."""
    user.pending_plan = plan.id
    await session.commit()

    text = t(
        "pay_howto",
        user.ui_lang,
        plan=_plan_title(plan, user.ui_lang),
        price=plan.price_label,
        card=settings.payment_card_number,
        holder=settings.payment_card_holder,
    )
    if settings.payment_contact:
        text += t("pay_contact", user.ui_lang, contact=settings.payment_contact)
    await message.answer(text)


@router.message(F.photo | F.document)
async def on_receipt(message: Message, bot: Bot, user: User) -> None:
    """A student sent a payment receipt. Pass it to the admins for approval.

    Only reacts when the student actually tapped a plan first, so ordinary photos
    fall through to the rest of the bot untouched.
    """
    if not user.pending_plan or user.pending_plan not in PLANS:
        return
    plan = PLANS[user.pending_plan]

    # A receipts channel is the shared queue when configured; admin DMs are the
    # fallback. Sending to both would put the same Approve button in two places.
    channel = settings.receipts_chat_id
    targets = [channel] if channel is not None else sorted(settings.admin_id_set)
    if not targets:
        log.error(
            "Receipt from %s but neither RECEIPTS_CHANNEL_ID nor ADMIN_IDS is set "
            "— nobody can approve it",
            user.id,
        )
        await message.answer(t("payments_unavailable", user.ui_lang))
        return

    name = message.from_user.full_name if message.from_user else str(user.id)
    username = f"@{message.from_user.username}" if message.from_user and message.from_user.username else "—"
    summary = (
        "💰 <b>Payment receipt</b>\n\n"
        f"From: {name} ({username})\n"
        f"User ID: <code>{user.id}</code>\n"
        f"Plan: <b>{plan.id}</b> — {plan.price_label} som for {plan.days} days\n\n"
        "Check the transfer actually arrived, then approve."
    )
    delivered = False
    for chat_id in targets:
        try:
            await message.send_copy(chat_id=chat_id)
            await bot.send_message(
                chat_id, summary, reply_markup=receipt_review_kb(user.id, plan.id)
            )
            delivered = True
        except Exception:
            log.exception("Could not deliver receipt from %s to %s", user.id, chat_id)

    if not delivered:
        # The receipt reached nobody — telling the student "we're checking it"
        # would be a lie, and their money is already sent.
        await message.answer(t("payments_unavailable", user.ui_lang))
        return
    await message.answer(t("pay_receipt_ok", user.ui_lang))


@router.callback_query(F.data.startswith("paid:"))
async def approve_receipt(
    callback: CallbackQuery, bot: Bot, user: User, session: AsyncSession
) -> None:
    if user.id not in settings.admin_id_set:
        await callback.answer()
        return

    _, raw_id, plan_id = callback.data.split(":", 2)
    plan = PLANS.get(plan_id)
    target = await session.get(User, int(raw_id))
    if plan is None or target is None:
        await callback.answer("Unknown user or plan", show_alert=True)
        return

    # pending_plan is cleared the moment a receipt is handled, so a second tap
    # (same admin twice, or two admins in the channel) finds nothing pending and
    # cannot credit the plan again.
    if target.pending_plan != plan.id:
        await callback.answer("Already handled", show_alert=True)
        return

    await credit_plan(session, target, plan)
    target.pending_plan = None
    await session.commit()
    log.info("Admin %s approved %s som from user %s (plan %s)", user.id, plan.uzs, target.id, plan.id)

    until = target.premium_until.strftime("%d.%m.%Y")
    try:
        await bot.send_message(target.id, t("pay_approved", target.ui_lang, date=until))
    except Exception:
        log.exception("Approved %s but could not notify them", target.id)

    await callback.message.edit_text(
        callback.message.html_text + f"\n\n✅ <b>Approved</b> — premium until {until}"
    )
    await callback.answer("Approved")


@router.callback_query(F.data.startswith("unpaid:"))
async def reject_receipt(
    callback: CallbackQuery, bot: Bot, user: User, session: AsyncSession
) -> None:
    if user.id not in settings.admin_id_set:
        await callback.answer()
        return

    target = await session.get(User, int(callback.data.split(":", 1)[1]))
    if target is None:
        await callback.answer("Unknown user", show_alert=True)
        return
    if target.pending_plan is None:
        await callback.answer("Already handled", show_alert=True)
        return

    target.pending_plan = None
    await session.commit()
    try:
        await bot.send_message(target.id, t("pay_rejected", target.ui_lang))
    except Exception:
        log.exception("Rejected %s but could not notify them", target.id)

    await callback.message.edit_text(callback.message.html_text + "\n\n❌ <b>Rejected</b>")
    await callback.answer("Rejected")
