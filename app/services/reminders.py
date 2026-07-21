"""Daily re-engagement nudges.

A background loop that, once a day per user, pings learners who were active
before but haven't practiced today. If a streak is at risk it leans on that
(loss aversion); otherwise it sends a friendly generic nudge. Telegram only
lets bots message users who have started them, so this is safe — and we catch
the "user blocked the bot" case and move on.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter

from app.config import settings
from app.db import SessionMaker, User, get_users_to_nudge, mark_nudged
from app.i18n import t

log = logging.getLogger(__name__)


def _nudge_text(user: User, today: dt.date) -> str:
    # Streak still alive from yesterday but not continued today → remind them.
    if user.streak and user.last_active == today - dt.timedelta(days=1):
        return t("nudge_streak", user.ui_lang, streak=user.streak)
    return t("nudge", user.ui_lang)


async def _send_nudges(bot: Bot) -> None:
    today = dt.date.today()
    async with SessionMaker() as session:
        users = await get_users_to_nudge(session, today)
        if not users:
            return
        sent = 0
        for user in users:
            try:
                await bot.send_message(user.id, _nudge_text(user, today))
                sent += 1
            except TelegramRetryAfter as e:
                await asyncio.sleep(e.retry_after)
            except TelegramForbiddenError:
                pass  # user blocked the bot — mark as nudged so we stop trying
            except Exception:
                log.exception("Nudge failed for user %s", user.id)
        # Mark everyone we looked at, so we don't re-nudge them today.
        await mark_nudged(session, users, today)
        if sent:
            log.info("Sent %d re-engagement nudge(s)", sent)


async def nudge_loop(bot: Bot) -> None:
    await asyncio.sleep(settings.nudge_first_delay_seconds)
    while True:
        try:
            await _send_nudges(bot)
        except Exception:
            log.exception("Nudge loop iteration failed")
        await asyncio.sleep(settings.nudge_interval_seconds)
