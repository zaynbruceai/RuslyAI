"""On-demand helpers behind the buttons under a message.

Everything here is generated lazily — only when the student actually taps
Help / Explain / a word / Translate — and cached (on the turn row, or in the
`word_defs` table) so a second tap costs nothing.
"""
from __future__ import annotations

import logging

from app.prompts import (
    COACH_SCHEMA,
    DEFINE_SCHEMA,
    build_coach_prompt,
    build_define_prompt,
    build_followup_prompt,
    build_translate_prompt,
)
from app.services.tutor import complete_json, complete_text

log = logging.getLogger(__name__)


async def coach_tips(rusly_message: str, level: str, ui_lang: str) -> dict:
    """"Help": what to say back to Rusly's last message, with ready phrases."""
    data = await complete_json(
        build_coach_prompt(level, ui_lang),
        [{"role": "user", "content": f"Rusly just said:\n\n{rusly_message}"}],
        COACH_SCHEMA,
        "coach_tips",
        max_tokens=900,
    )
    return {
        "what_to_answer": [str(x).strip() for x in (data.get("what_to_answer") or []) if str(x).strip()][:3],
        "phrases": [
            {"ru": str(p.get("ru", "")).strip(), "translation": str(p.get("translation", "")).strip()}
            for p in (data.get("phrases") or [])
            if isinstance(p, dict) and str(p.get("ru", "")).strip()
        ][:4],
        "example": str(data.get("example") or "").strip(),
    }


async def define_word(word: str, context: str, ui_lang: str) -> dict:
    """Dictionary entry for a tapped word, disambiguated by the sentence it sat in."""
    data = await complete_json(
        build_define_prompt(ui_lang),
        [
            {
                "role": "user",
                "content": f"Tapped word: «{word}»\nSentence it appeared in: {context}",
            }
        ],
        DEFINE_SCHEMA,
        "define_word",
        max_tokens=700,
    )
    return {
        "word": str(data.get("word") or word).strip(),
        "stress": str(data.get("stress") or "").strip(),
        "pos": str(data.get("pos") or "").strip(),
        "translation": str(data.get("translation") or "").strip(),
        "form": str(data.get("form") or "").strip(),
        "meanings": [
            {
                "definition": str(m.get("definition", "")).strip(),
                "example": str(m.get("example", "")).strip(),
            }
            for m in (data.get("meanings") or [])
            if isinstance(m, dict) and str(m.get("definition", "")).strip()
        ][:3],
    }


async def answer_followup(
    question: str, user_text: str, correction: str, explanation: str, level: str, ui_lang: str
) -> str:
    """Free-form follow-up about a correction, asked from the Explain panel."""
    context = (
        f"The student wrote: {user_text}\n"
        f"Corrected version: {correction or '(nothing to correct)'}\n"
        f"Explanation already shown to them: {explanation or '(none)'}\n\n"
        f"Their question: {question}"
    )
    return await complete_text(
        build_followup_prompt(level, ui_lang), [{"role": "user", "content": context}], max_tokens=500
    )


async def translate(text: str, ui_lang: str) -> str:
    return await complete_text(
        build_translate_prompt(ui_lang), [{"role": "user", "content": text}], max_tokens=700
    )
