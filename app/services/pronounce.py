"""Pronunciation scoring for the "Score" button.

Two paths, best-effort:

1. Audio path (preferred) — the Telegram voice note is transcoded to mp3 with
   ffmpeg and handed to an audio-capable OpenAI model, which can genuinely hear
   sounds, stress and intonation.
2. Transcript path (fallback, used when ffmpeg or the audio model is
   unavailable) — scores what a transcript plus the speaking rate can honestly
   support and leaves `prosody` at 0, which the UI renders as "not measured"
   instead of inventing a number.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
import shutil

from app.config import settings
from app.prompts import (
    SCORE_METRICS,
    SCORE_SCHEMA,
    build_score_prompt_audio,
    build_score_prompt_text,
)
from app.services.tutor import _get_openai, complete_json

log = logging.getLogger(__name__)

_WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)


def _has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


async def _to_mp3(audio: bytes) -> bytes | None:
    """Telegram sends OGG/Opus; the audio model accepts only wav/mp3."""
    if not _has_ffmpeg():
        return None
    try:
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-i", "pipe:0", "-f", "mp3", "-ar", "16000", "-ac", "1", "pipe:1",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        out, err = await asyncio.wait_for(proc.communicate(audio), timeout=30)
    except (OSError, asyncio.TimeoutError):
        log.exception("ffmpeg transcode failed")
        return None
    if proc.returncode != 0 or not out:
        log.warning("ffmpeg returned %s: %s", proc.returncode, err[:200].decode(errors="replace"))
        return None
    return out


def _clamp(value) -> int:
    try:
        return max(0, min(100, int(round(float(value)))))
    except (TypeError, ValueError):
        return 0


def _normalize(data: dict, transcript: str, audio_based: bool) -> dict:
    scores = {m: _clamp(data.get(m)) for m in SCORE_METRICS}
    if not audio_based:
        scores["prosody"] = 0  # never guessed from text — the UI hides a 0 bar

    # Keep only error words that really occur in the transcript, so the Mini App
    # can highlight them by exact match.
    present = {w.lower() for w in _WORD_RE.findall(transcript)}
    error_words = [
        w for w in (str(x).strip() for x in (data.get("error_words") or []))
        if w and w.strip(".,!?…").lower() in present
    ][:8]

    measured = [v for v in scores.values() if v > 0]
    return {
        **scores,
        "overall": round(sum(measured) / len(measured)) if measured else 0,
        "error_words": error_words,
        "tip": str(data.get("tip") or "").strip(),
        "audio_based": audio_based,
        "transcript": transcript,
    }


def _extract_json(raw: str) -> dict:
    """Audio models don't accept response_format, so the JSON may arrive wrapped
    in prose or a ```json fence — take the outermost object."""
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        return {}
    try:
        data = json.loads(raw[start : end + 1])
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


async def _score_audio(mp3: bytes, transcript: str, level: str, ui_lang: str) -> dict:
    import base64

    response = await _get_openai().chat.completions.create(
        model=settings.pronunciation_audio_model,
        modalities=["text"],
        messages=[
            {"role": "system", "content": build_score_prompt_audio(level, ui_lang)},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            f"Transcript: {transcript}\n\n"
                            "Reply with nothing but a JSON object with these keys: "
                            f"{', '.join(SCORE_METRICS)} (integers 0-100), "
                            "error_words (array of strings), tip (string)."
                        ),
                    },
                    {
                        "type": "input_audio",
                        "input_audio": {
                            "data": base64.b64encode(mp3).decode(),
                            "format": "mp3",
                        },
                    },
                ],
            },
        ],
    )
    data = _extract_json(response.choices[0].message.content or "")
    if not data:
        raise ValueError("audio model returned no JSON")  # falls back to transcript scoring
    return _normalize(data, transcript, audio_based=True)


async def _score_transcript(transcript: str, level: str, ui_lang: str, duration: int) -> dict:
    words = len(_WORD_RE.findall(transcript))
    data = await complete_json(
        build_score_prompt_text(level, ui_lang, duration, words),
        [{"role": "user", "content": f"Transcript of the voice message:\n\n{transcript}"}],
        SCORE_SCHEMA,
        "pronunciation_score",
        max_tokens=800,
    )
    return _normalize(data, transcript, audio_based=False)


async def score_voice(
    audio: bytes | None, transcript: str, level: str, ui_lang: str, duration: int
) -> dict:
    """Score a voice message. Falls back to transcript-only scoring on any failure."""
    if audio and settings.pronunciation_audio_enabled:
        mp3 = await _to_mp3(audio)
        if mp3:
            try:
                return await _score_audio(mp3, transcript, level, ui_lang)
            except Exception:
                log.exception("Audio pronunciation scoring failed, falling back to transcript")
    return await _score_transcript(transcript, level, ui_lang, duration)
