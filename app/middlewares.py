"""Injects a DB session and the current User into every handler."""
import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

from app.db import SessionMaker, get_or_create_user


class ThrottleMiddleware(BaseMiddleware):
    """Per-user flood protection.

    Each message/voice turn triggers paid LLM + STT + TTS calls, so a user
    spamming messages could run up cost or overload the bot. This drops turns
    that arrive faster than `min_interval` seconds apart, warning the user at
    most once per `notice_cooldown`.
    """

    def __init__(self, min_interval: float = 1.2, notice_cooldown: float = 5.0) -> None:
        self.min_interval = min_interval
        self.notice_cooldown = notice_cooldown
        self._last_seen: dict[int, float] = {}
        self._last_notice: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user is not None:
            now = time.monotonic()
            prev = self._last_seen.get(tg_user.id, 0.0)
            self._last_seen[tg_user.id] = now
            if now - prev < self.min_interval:
                if now - self._last_notice.get(tg_user.id, 0.0) > self.notice_cooldown:
                    self._last_notice[tg_user.id] = now
                    if isinstance(event, Message):
                        try:
                            await event.answer("⏳ Sekin-asta, iltimos / Помедленнее 🙏")
                        except Exception:
                            pass
                return None  # drop this update
        return await handler(event, data)


class UserMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        async with SessionMaker() as session:
            data["session"] = session
            if tg_user is not None:
                data["user"] = await get_or_create_user(session, tg_user)
            return await handler(event, data)
