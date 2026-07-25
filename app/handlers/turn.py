"""The "Help" button under Rusly's messages: what to answer, in one tap.

Everything else that hangs off a message (Explain, Score, Text) opens the Mini
App; Help answers right inside the chat, because a student who is stuck wants
the phrases next to the conversation, not in another screen.
"""
import html
import json
import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import User, get_turn, set_turn_field
from app.i18n import t
from app.keyboards import reply_kb
from app.services.coach import coach_tips

log = logging.getLogger(__name__)
router = Router(name="turn")


def _format_tips(tips: dict, ui_lang: str) -> str:
    """A single expandable quote block — long enough to be useful, collapsed by
    default so it never buries the conversation."""
    lines = []
    if tips.get("what_to_answer"):
        lines.append(f"<b>{t('help_what', ui_lang)}</b>")
        lines += [f"• {html.escape(x)}" for x in tips["what_to_answer"]]
    if tips.get("phrases"):
        lines.append(f"\n<b>{t('help_phrases', ui_lang)}</b>")
        lines += [
            f"• <code>{html.escape(p['ru'])}</code>\n  <i>{html.escape(p['translation'])}</i>"
            for p in tips["phrases"]
        ]
    if tips.get("example"):
        lines.append(f"\n<b>{t('help_example', ui_lang)}</b>")
        lines.append(f"<i>{html.escape(tips['example'])}</i>")
    body = "\n".join(lines)
    return f"<blockquote expandable>{body}</blockquote>"


@router.callback_query(F.data.startswith("help:"))
async def on_help(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    try:
        turn_id = int(callback.data.split(":", 1)[1])
    except ValueError:
        await callback.answer()
        return

    turn = await get_turn(session, turn_id, user.id)
    if turn is None:
        await callback.answer()
        return

    await callback.answer()
    try:
        if turn.coach_json:
            tips = json.loads(turn.coach_json)
        else:
            tips = await coach_tips(turn.reply, user.level, user.ui_lang)
            await set_turn_field(session, turn, "coach_json", json.dumps(tips, ensure_ascii=False))
    except Exception:
        log.exception("Coach tips failed for turn %s", turn_id)
        await callback.message.answer(t("error", user.ui_lang))
        return

    await callback.message.answer(_format_tips(tips, user.ui_lang))

    # Tick the button so the student can see they've already used it here.
    try:
        await callback.message.edit_reply_markup(
            reply_markup=reply_kb(turn_id, user.ui_lang, voice=turn.is_voice, help_used=True)
        )
    except Exception:
        pass  # message too old to edit — the tips are already delivered
