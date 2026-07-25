"""The tutor brain: Claude (preferred) or GPT, returning structured JSON."""
from __future__ import annotations

import json
import logging
import re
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
    level_estimate: str = ""


# Models transliterate their own name into Cyrillic every so often («Я — Русли»)
# no matter how firmly the prompt forbids it, so the brand is enforced here too.
# Deliberately narrow: it must not touch «Руслан», which is a common first name
# among the students themselves, nor «русский».
_NAME_SLIP = re.compile(r"\bРусл(?:и|ы|я|е|ю|ей|ию|ии)\b|\bРус[яю]\b")


def _fix_name(text: str) -> str:
    return _NAME_SLIP.sub("Rusly", text)


def _parse(data: dict) -> TutorReply:
    return TutorReply(
        reply=_fix_name(str(data.get("reply") or "").strip()),
        correction=str(data.get("correction") or "").strip(),
        explanation=str(data.get("explanation") or "").strip(),
        new_words=[w for w in (data.get("new_words") or []) if isinstance(w, dict)][:3],
        level_estimate=str(data.get("level_estimate") or "").strip().upper(),
    )


def _to_llm_history(history: list[ChatMessage], user_text: str) -> list[dict]:
    messages = [{"role": m.role, "content": m.content} for m in history]
    messages.append({"role": "user", "content": user_text})
    # First message must be from the user
    while messages and messages[0]["role"] != "user":
        messages.pop(0)
    return messages


async def complete_json(
    system: str,
    messages: list[dict],
    schema: dict,
    name: str,
    max_tokens: int = 1500,
) -> dict:
    """Ask the configured LLM for a schema-constrained JSON object.

    Shared by every structured feature (tutor reply, Help coaching, pronunciation
    score, dictionary lookup) so provider differences live in exactly one place.
    Returns {} if the model somehow answers with non-JSON.
    """
    if settings.llm_provider == "anthropic":
        response = await _get_anthropic().messages.create(
            model=settings.anthropic_model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            output_config={"format": {"type": "json_schema", "schema": schema}},
        )
        raw = next((b.text for b in response.content if b.type == "text"), "")
    else:
        response = await _get_openai().chat.completions.create(
            model=settings.openai_chat_model,
            max_tokens=max_tokens,
            messages=[{"role": "system", "content": system}, *messages],
            response_format={
                "type": "json_schema",
                "json_schema": {"name": name, "strict": True, "schema": schema},
            },
        )
        raw = response.choices[0].message.content or ""

    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        log.warning("%s returned non-JSON output", name)
        return {}
    return data if isinstance(data, dict) else {}


async def complete_text(system: str, messages: list[dict], max_tokens: int = 600) -> str:
    """Plain-text completion (follow-up answers, translations)."""
    if settings.llm_provider == "anthropic":
        response = await _get_anthropic().messages.create(
            model=settings.anthropic_model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
        )
        return next((b.text for b in response.content if b.type == "text"), "").strip()

    response = await _get_openai().chat.completions.create(
        model=settings.openai_chat_model,
        max_tokens=max_tokens,
        messages=[{"role": "system", "content": system}, *messages],
    )
    return (response.choices[0].message.content or "").strip()


async def ask_tutor(user: User, history: list[ChatMessage], user_text: str) -> TutorReply:
    # An empty history means this is the opening message, so Rusly introduces
    # herself instead of replying as if they were already mid-conversation.
    data = await complete_json(
        build_system_prompt(user.level, user.persona, user.ui_lang, first_turn=not history),
        _to_llm_history(history, user_text),
        TUTOR_SCHEMA,
        "tutor_reply",
    )
    return _parse(data)
