import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str
    openai_api_key: str
    anthropic_api_key: str | None = None

    database_url: str = "sqlite+aiosqlite:///rusly.db"

    free_total_messages: int = 5
    premium_days: int = 30  # default grant length for admin /grant

    # Telegram Payments provider token for local cards (Payme / Click / Uzum):
    # @BotFather -> /mybots -> your bot -> Payments -> pick the provider.
    # Empty means checkout is disabled: the paywall says so instead of failing.
    payment_provider_token: str = ""

    # Manual card transfer — how money is collected until there is a merchant
    # account. The student transfers to this card and sends the receipt; an admin
    # approves it in chat and the bot credits the plan.
    payment_card_number: str = ""
    payment_card_holder: str = ""
    payment_contact: str = ""  # @username to ask about a payment

    # Channel that receives payment receipts with Approve / Reject buttons.
    # A shared queue beats DMs: every admin sees the same list and the history
    # stays in one place. When set, receipts go here instead of admin DMs.
    receipts_channel_id: str = ""

    # Premium plans — {days} for {price} so'm. Telegram bills UZS with two
    # decimals (exp=2), so Plan.amount multiplies by 100; Telegram's own minimum
    # invoice is ~12 981 so'm, which every plan here clears.
    plan_weekly_days: int = 7
    plan_weekly_uzs: int = 29_000
    plan_monthly_days: int = 30
    plan_monthly_uzs: int = 79_000
    plan_quarterly_days: int = 90
    plan_quarterly_uzs: int = 189_000

    # Fair-use: max voice replies per day. Text stays unlimited. Voice is the
    # expensive turn (STT + TTS on top of the model), so this cap is what stops a
    # single heavy user from costing more than their subscription: at 25/day a
    # max-usage subscriber cost ~$9.78/month against a 79 000 so'm (~$6.69) plan.
    voice_daily_cap: int = 12

    # Comma-separated Telegram user IDs allowed to run admin commands (e.g. /grant).
    admin_ids: str = ""

    @property
    def admin_id_set(self) -> set[int]:
        return {int(x) for x in self.admin_ids.replace(" ", "").split(",") if x}

    @property
    def payments_enabled(self) -> bool:
        """Automatic checkout (Telegram Payments) is configured."""
        return bool(self.payment_provider_token)

    @property
    def manual_payment_enabled(self) -> bool:
        """Card-transfer checkout: student sends a receipt, an admin approves."""
        return bool(self.payment_card_number)

    @property
    def receipts_chat_id(self) -> int | None:
        """Channel id for receipts, or None if unset/misconfigured.

        Parsed defensively: a channel id pasted with stray text would otherwise
        crash every receipt instead of just falling back to admin DMs.
        """
        raw = self.receipts_channel_id.strip()
        try:
            return int(raw)
        except ValueError:
            return None

    openai_chat_model: str = "gpt-4o"
    anthropic_model: str = "claude-opus-4-8"

    stt_model: str = "whisper-1"

    # Pronunciation scoring ("Score" button). When ffmpeg is available the voice
    # note is transcoded to mp3 and sent to an audio-capable model, which can
    # actually hear accent and intonation. Without ffmpeg (or on any error) we
    # fall back to scoring the transcript alone and hide the audio-only metrics.
    pronunciation_audio_model: str = "gpt-audio-mini"
    pronunciation_audio_enabled: bool = True

    # Optional avatar shown with the very first greeting: a sticker/photo file_id
    # or a public image URL. Empty = greet with text only.
    start_photo: str = ""

    # TTS: if an ElevenLabs key is set, it is used (much more native Russian accent);
    # otherwise falls back to OpenAI TTS.
    elevenlabs_api_key: str | None = None
    elevenlabs_voice_id: str = "21m00Tcm4TlvDq8ikWAM"  # pick a native Russian voice in the Voice Library
    elevenlabs_model: str = "eleven_flash_v2_5"
    tts_model: str = "gpt-4o-mini-tts"
    tts_voice: str = "nova"

    @property
    def tts_provider(self) -> str:
        return "elevenlabs" if self.elevenlabs_api_key else "openai"

    # How many past messages to feed the tutor as conversation context
    history_messages: int = 12

    # Daily re-engagement nudges for users who didn't practice today.
    nudges_enabled: bool = True
    nudge_interval_seconds: int = 1800  # how often the scheduler checks (30 min)
    nudge_first_delay_seconds: int = 60  # wait after startup before first check

    # Mini App: public HTTPS URL where the web app is reachable (empty = disabled).
    # Locally, use a tunnel (e.g. `cloudflared tunnel --url http://localhost:8080`).
    webapp_url: str = ""
    webapp_host: str = "0.0.0.0"
    webapp_port: int = 8080

    @property
    def llm_provider(self) -> str:
        return "anthropic" if self.anthropic_api_key else "openai"

    @property
    def sqlalchemy_url(self) -> str:
        """Normalize a plain Postgres URL (as Railway/Heroku provide) to async asyncpg."""
        url = self.database_url
        for prefix in ("postgresql://", "postgres://"):
            if url.startswith(prefix):
                return "postgresql+asyncpg://" + url[len(prefix):]
        return url

    @property
    def port(self) -> int:
        """Railway (and most PaaS) inject the public port via $PORT."""
        return int(os.environ.get("PORT", self.webapp_port))

    @property
    def public_webapp_url(self) -> str:
        """Explicit WEBAPP_URL wins; otherwise fall back to Railway's public domain."""
        if self.webapp_url:
            return self.webapp_url.rstrip("/")
        domain = os.environ.get("RAILWAY_PUBLIC_DOMAIN", "")
        return f"https://{domain}" if domain else ""

    @property
    def mini_app_url(self) -> str:
        """The Mini App is served under /app; the root URL hosts the marketing page."""
        base = self.public_webapp_url
        return f"{base}/app" if base else ""


settings = Settings()
