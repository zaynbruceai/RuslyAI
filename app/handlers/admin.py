"""Admin-only commands, gated by ADMIN_IDS in .env.

Non-admins are silently ignored (the command simply does nothing for them),
so these commands aren't advertised in the bot menu.
"""
import logging

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import User, get_admin_stats, grant_premium
from sqlalchemy.ext.asyncio import AsyncSession

log = logging.getLogger(__name__)
router = Router(name="admin")

_USAGE = "Usage: <code>/grant &lt;user_id&gt; [days]</code>"
# Only for the rough USD line in /adminstats — som revenue is the real figure.
UZS_PER_USD = 11_800


def _is_admin(user_id: int) -> bool:
    return user_id in settings.admin_id_set


@router.message(Command("grant"))
async def cmd_grant(
    message: Message, command: CommandObject, user: User, session: AsyncSession
) -> None:
    if not _is_admin(user.id):
        return  # silently ignore — not an admin

    args = (command.args or "").split()
    if not args:
        await message.answer(_USAGE)
        return
    try:
        target_id = int(args[0])
        days = int(args[1]) if len(args) > 1 else settings.premium_days
    except ValueError:
        await message.answer("❌ Invalid arguments.\n" + _USAGE)
        return
    if days <= 0:
        await message.answer("❌ Days must be a positive number.")
        return

    target = await grant_premium(session, target_id, days)
    if target is None:
        await message.answer(
            f"❌ No user with id <code>{target_id}</code>. "
            "They must open the bot (/start) at least once first."
        )
        return

    until = target.premium_until.strftime("%d.%m.%Y")
    await message.answer(
        f"✅ Granted <b>{days} days</b> of Premium to <code>{target_id}</code>"
        f"{' (@' + target.username + ')' if target.username else ''} — "
        f"active until <b>{until}</b>."
    )
    log.info("Admin %s granted %d days premium to %s", user.id, days, target_id)


@router.message(Command("adminstats"))
async def cmd_adminstats(message: Message, user: User, session: AsyncSession) -> None:
    if not _is_admin(user.id):
        return
    s = await get_admin_stats(session)
    # Conversion = paid / onboarded (users who actually tried the bot).
    conv = (s["paid"] / s["onboarded"] * 100) if s["onboarded"] else 0.0
    uzs = s["total_uzs"]
    usd = uzs / UZS_PER_USD
    sources = "\n".join(f"  • {src}: {cnt}" for src, cnt in sorted(
        s["by_source"].items(), key=lambda kv: kv[1], reverse=True)) or "  • —"
    await message.answer(
        "📊 <b>Admin — metrics</b>\n\n"
        f"👥 Total users: <b>{s['total']}</b>\n"
        f"🚀 Onboarded (sent ≥1 msg): <b>{s['onboarded']}</b>\n"
        f"🟢 Active today: <b>{s['active_today']}</b>\n"
        f"⭐ Premium now: <b>{s['premium_now']}</b>\n"
        f"💳 Ever paid: <b>{s['paid']}</b>\n"
        f"📈 Conversion (paid/onboarded): <b>{conv:.1f}%</b>\n"
        f"💰 Revenue: <b>{uzs:,} so'm</b> (≈ ${usd:,.0f})\n\n"
        f"<b>Paid by source:</b>\n{sources}"
    )
