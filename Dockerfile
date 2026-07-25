FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# ffmpeg transcodes Telegram's OGG/Opus voice notes to mp3 for the pronunciation
# scorer (the audio model only accepts wav/mp3). Without it the bot still works —
# scoring silently falls back to transcript-only analysis.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# The bot polls Telegram AND serves the Mini App on $PORT (Railway injects it).
CMD ["python", "-m", "app.main"]
