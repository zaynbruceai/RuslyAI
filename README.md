# Rusly 🇷🇺 — AI Russian Tutor for Telegram

A Telegram bot for learning Russian through conversation — text **and voice**. Inspired by bots like Chatty (English tutor), built for Russian learners.

## What it does

- ⚡ **No onboarding** — press Start and you're already talking: one tap on "Salom, Rusly! 👋" opens the conversation. Interface language comes from the Telegram client and the level is detected silently from the first messages (no menus, no quiz)
- 💬 **Conversation practice** — chat in Russian at your level (A0–C1); the bot stays in character (friend, strict teacher, Moscow barista, taxi driver, psychologist)
- 🎙 **Voice practice** — send a voice message and Rusly answers with her own voice; **Text** reveals the transcript in the Mini App (listening first, reading second) and **Help** hands you phrases when you're stuck
- ✏️ **Corrections you can read at a glance** — the sentence comes back marked up, wrong word struck through and the fix in bold (`я <s>жить</s> <b>живу</b> в Ташкенте`), with **Explain** and **Score** underneath
- 🎯 **Pronunciation scorecard** — tap **Score** after a voice message for accuracy, fluency, intonation, grammar, vocabulary and topic bars, plus your transcript with mispronounced words underlined
- 👆 **Tap any word** — in the Mini App, tapping a Russian word opens a dictionary card: stress, part of speech, translation, the grammatical form you tapped, and example sentences
- ⌨️ **Transliteration friendly** — beginners can type "privet kak dela" and still get corrected in Cyrillic
- 📖 **Vocabulary** — new words from each reply are saved automatically with spoiler-hidden translations (`/words`)
- 📊 **Progress** — message count, day streak, saved words (`/stats`)
- ⭐ **Premium** — new users get 5 free messages total, then hit the paywall; unlimited from 29 000 so'm, paid by UzCard/Humo card inside Telegram (`/premium`)
- 🌍 **Multi-language ready** — UI is in the learner's language (English/Russian now; adding Spanish etc. is a dictionary entry in `app/i18n.py`, not a rewrite)
- 📱 **Mini App** — a Telegram web app inside the bot (`/app` or the menu button): progress dashboard, word flashcards with flip animation, settings, and one-tap Premium purchase. The same app also serves the per-message panels (Explain / Score / Text) opened from buttons in the chat

## Architecture

```
Telegram voice/text
      │
      ▼
aiogram 3 handlers ──► Whisper STT (voice only)
      │
      ▼
Tutor brain: Claude (claude-opus-4-8, structured JSON) or GPT-4o fallback
      │
      ├──► SQLite/Postgres: history, users, vocab, usage, subscriptions, turns
      ▼
Marked-up correction  +  voice reply (ElevenLabs / OpenAI TTS)
   [Explain] [Score]        [Text] [Help]
        │                      │      └─► coaching tips posted in the chat
        └──────────────────────┴─────────► Mini App panel, /api/turn
                                            (score & translation computed on
                                             first open, then cached per turn)
```

Everything behind a button is lazy: a voice message is only scored if the student
taps **Score** (the recording is re-downloaded from Telegram at that point), and a
reply is only translated if they tap **Translate**.

## Setup

1. Create a bot with [@BotFather](https://t.me/BotFather), copy the token.
2. Get an [OpenAI API key](https://platform.openai.com/) (required — Whisper + TTS) and optionally an [Anthropic API key](https://console.anthropic.com/) (recommended — Claude becomes the tutor brain).
3. Configure and run:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env        # then fill in your tokens
python -m app.main
```

The database (SQLite file `rusly.db`) is created automatically on first run. For production, set `DATABASE_URL` to Postgres.

## Taking payments

Premium is sold in Uzbek som on three plans (29 000 / 79 000 / 189 000 so'm for
7 / 30 / 90 days), tuned so the margin holds after API costs. There are two rails
and the bot picks one from config — no code change to switch:

**Manual card transfer** (no business registration needed). Set `PAYMENT_CARD_NUMBER`,
`PAYMENT_CARD_HOLDER` and `ADMIN_IDS`. The student taps a plan, sees the card,
transfers the som and sends a receipt screenshot; the bot forwards it with
Approve / Reject buttons, and Approve credits the plan instantly. Set
`RECEIPTS_CHANNEL_ID` (bot added to the channel as an admin) to collect receipts
in a shared channel instead of admin DMs — one queue, full history, and every
admin sees the same list. Approving is still limited to `ADMIN_IDS`, and a
receipt can only be approved once however many people tap the button.

**Telegram Payments** (automatic). Set `PAYMENT_PROVIDER_TOKEN` from @BotFather →
`/mybots` → Payments → Payme / Click / Uzum. This takes precedence over the manual
rail the moment it is set, so migrating is one environment variable. Uzbek law
requires acquirers to settle into a business account, so this needs a registered
YaTT or LLC.

With neither set, the paywall tells students payments are being connected rather
than failing. Note UZS is billed with two decimals — `Plan.amount` multiplies the
som price by 100, and Telegram's minimum invoice is ~12 981 so'm.

## Mini App setup (optional)

The bot serves the Mini App on port 8080 (`WEBAPP_PORT`). Telegram requires a **public HTTPS URL**:

- **Local testing:** run `cloudflared tunnel --url http://localhost:8080` (or ngrok), paste the generated `https://...` URL into `WEBAPP_URL` in `.env`, restart the bot.
- **Production:** point your domain (with TLS, e.g. behind nginx/Caddy) at the bot server's port 8080 and set `WEBAPP_URL=https://yourdomain.com`.

When `WEBAPP_URL` is set, the bot adds an "App" menu button and enables `/app`. The Mini App authenticates users via Telegram's signed `initData` (HMAC-verified server-side) — no separate login.

## Costs per voice exchange (approx.)

| Component | Cost |
|---|---|
| Whisper STT | ~$0.006/min |
| LLM reply | ~$0.01–0.03 |
| TTS reply | ~$0.01 |
| Pronunciation score (only if **Score** is tapped) | ~$0.01 |

This is why the free trial is capped (`FREE_TOTAL_MESSAGES`, lifetime per user) — tune it against your Premium price.

## Project layout

```
app/
  main.py          — entrypoint (polling)
  config.py        — settings from .env
  db.py            — models + repository (SQLAlchemy async)
  prompts.py       — tutor system prompt, personas, levels, JSON schema
  i18n.py          — UI strings (en/ru)
  keyboards.py     — inline keyboards
  middlewares.py   — per-update DB session + user loading
  textdiff.py      — word-level diff for marked-up corrections
  services/
    tutor.py       — Claude/GPT call with structured output
    stt.py         — Whisper transcription
    tts.py         — Russian voice synthesis
    pronounce.py   — pronunciation scoring (audio model, transcript fallback)
    coach.py       — Help tips, dictionary lookups, follow-ups, translation
  handlers/
    start.py       — greeting + one-tap opener (no menus)
    chat.py        — core text/voice conversation loop
    turn.py        — the Help button
    settings.py    — level/persona/voice/language settings
    vocab.py       — /words
    stats.py       — /stats
    payments.py    — /premium via Telegram Payments (UZS, Payme/Click)
```
