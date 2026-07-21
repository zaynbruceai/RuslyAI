"""Text-to-speech.

Providers:
- elevenlabs (preferred when ELEVENLABS_API_KEY is set) — near-native Russian accent.
- openai (fallback) — simpler, but the accent is noticeably English.

Telegram sendVoice accepts OGG/Opus and MP3, so both providers' output works directly.
"""
import httpx

from app.config import settings
from app.services.tutor import _get_openai

_http: httpx.AsyncClient | None = None


def _get_http() -> httpx.AsyncClient:
    global _http
    if _http is None:
        _http = httpx.AsyncClient(timeout=60)
    return _http


async def _synthesize_elevenlabs(text: str) -> bytes:
    response = await _get_http().post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{settings.elevenlabs_voice_id}",
        params={"output_format": "mp3_44100_128"},
        headers={"xi-api-key": settings.elevenlabs_api_key},
        json={
            "text": text,
            "model_id": settings.elevenlabs_model,
            "language_code": "ru",
        },
    )
    response.raise_for_status()
    return response.content


async def _synthesize_openai(text: str) -> bytes:
    response = await _get_openai().audio.speech.create(
        model=settings.tts_model,
        voice=settings.tts_voice,
        input=text,
        response_format="opus",
        instructions="Speak natural, clearly articulated Russian at a calm, friendly pace suitable for a language learner.",
    )
    return response.content


async def synthesize(text: str) -> bytes:
    if settings.tts_provider == "elevenlabs":
        return await _synthesize_elevenlabs(text)
    return await _synthesize_openai(text)
