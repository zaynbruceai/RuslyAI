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
from app.db import User, grant_premium

log = logging.getLogger(__name__)
router = Router(name="admin")

_USAGE = "Usage: <code>/grant &lt;user_id&gt; [days]</code>"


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
