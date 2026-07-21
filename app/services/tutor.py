"""The tutor brain: Claude (preferred) or GPT, returning structured JSON."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

from app.config import settings
from app.db import ChatMessage, User
from app.prompts import TUTOR_SCHEMA, build_system_prompt

log = logging.getLogger(__name__)

_anthropic_client = None
_openai_client = None


def _get_anthropic():
    global _anthropic_client
    if _anthropic_client is None:
        from anthropic import AsyncAnthropic

        _anthropic_client = AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _anthropic_client


def _get_openai():
    global _openai_client
    if _openai_client is None:
        from openai import AsyncOpenAI

        _openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _openai_client


@dataclass
class TutorReply:
    reply: str
    correction: str = ""
    explanation: str = ""
    new_words: list[dict] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)


def _parse(raw: str) -> TutorReply:
    try:
        data = json.loads(raw)
        return TutorReply(
            reply=str(data.get("reply") or "").strip(),
            correction=str(data.get("correction") or "").strip(),
            explanation=str(data.get("explanation") or "").strip(),
            new_words=[w for w in (data.get("new_words") or []) if isinstance(w, dict)][:3],
            suggestions=[
                str(s).strip() for s in (data.get("suggestions") or []) if str(s).strip()
            ][:3],
        )
    except (json.JSONDecodeError, TypeError):
        log.warning("Tutor returned non-JSON output, using raw text")
        return TutorReply(reply=raw.strip())


def _to_llm_history(history: list[ChatMessage], user_text: str) -> list[dict]:
    messages = [{"role": m.role, "content": m.content} for m in history]
    messages.append({"role": "user", "content": user_text})
    # First message must be from the user
    while messages and messages[0]["role"] != "user":
        messages.pop(0)
    return messages


async def ask_tutor(user: User, history: list[ChatMessage], user_text: str) -> TutorReply:
    system = build_system_prompt(user.level, user.persona, user.ui_lang)
    messages = _to_llm_history(history, user_text)

    if settings.llm_provider == "anthropic":
        response = await _get_anthropic().messages.create(
            model=settings.anthropic_model,
            max_tokens=1500,
            system=system,
            messages=messages,
            output_config={"format": {"type": "json_schema", "schema": TUTOR_SCHEMA}},
        )
        raw = next((b.text for b in response.content if b.type == "text"), "")
    else:
        response = await _get_openai().chat.completions.create(
            model=settings.openai_chat_model,
            max_tokens=1500,
            messages=[{"role": "system", "content": system}, *messages],
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "tutor_reply", "strict": True, "schema": TUTOR_SCHEMA},
            },
        )
        raw = response.choices[0].message.content or ""

    return _parse(raw)
