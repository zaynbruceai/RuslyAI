"""Speech-to-text via OpenAI Whisper. Telegram voice is OGG/Opus — Whisper accepts it directly."""
from app.config import settings
from app.services.tutor import _get_openai


async def transcribe(audio: bytes) -> str:
    result = await _get_openai().audio.transcriptions.create(
        model=settings.stt_model,
        file=("voice.ogg", audio, "audio/ogg"),
    )
    return (result.text or "").strip()
