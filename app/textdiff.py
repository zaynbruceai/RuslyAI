"""Word-level diff between what the student said and the corrected version.

Renders the way a human would mark up a sentence — the wrong word struck
through, the fix right next to it in bold:

    Привет, я <s>жить</s> <b>живу</b> в Ташкенте.

`diff_parts` returns the same information as data so the Mini App can style it
with CSS, and `correction_html` turns it into Telegram-flavoured HTML.
"""
from __future__ import annotations

import html
import re
from difflib import SequenceMatcher

_EDGE_PUNCT = re.compile(r"^[^\w]+|[^\w]+$", re.UNICODE)


def _key(token: str) -> str:
    """What counts as "the same word" for diffing: case and edge punctuation are
    ignored, so a missing comma or a capital letter is fixed quietly instead of
    being struck through as if the student used the wrong word."""
    return _EDGE_PUNCT.sub("", token).lower()


def diff_parts(original: str, corrected: str) -> list[dict]:
    """Tokens tagged with "same" | "wrong" (removed) | "fix" (added)."""
    a, b = original.split(), corrected.split()
    matcher = SequenceMatcher(None, [_key(w) for w in a], [_key(w) for w in b])

    parts: list[dict] = []
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            parts.append({"op": "same", "text": " ".join(b[j1:j2])})
        else:
            if i2 > i1:
                parts.append({"op": "wrong", "text": " ".join(a[i1:i2])})
            if j2 > j1:
                parts.append({"op": "fix", "text": " ".join(b[j1:j2])})
    return [p for p in parts if p["text"]]


# Below this share of unchanged words the two sentences have nothing in common
# worth aligning — typically transliterated input ("ya jivu v Tashkente") against
# a Cyrillic correction, where a word diff would strike out the entire sentence.
MIN_OVERLAP = 0.3


def correction_html(original: str, corrected: str) -> str:
    """The corrected sentence with the diff marked up for Telegram.

    Falls back to the plain corrected sentence when the student wrote in a
    different script, since marking up every single word teaches nothing.
    """
    if not corrected.strip():
        return ""

    parts = diff_parts(original, corrected)
    kept = sum(len(p["text"].split()) for p in parts if p["op"] == "same")
    if kept < MIN_OVERLAP * len(corrected.split()):
        return html.escape(corrected)

    tags = {"same": "{}", "wrong": "<s>{}</s>", "fix": "<b>{}</b>"}
    return " ".join(tags[p["op"]].format(html.escape(p["text"])) for p in parts)
