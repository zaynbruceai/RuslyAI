# Deploying Rusya to Railway

The bot runs one process that both polls Telegram and serves the Mini App on `$PORT`.
Railway injects `PORT` and a public HTTPS domain automatically — no tunnel needed.

## Steps

1. **Push this repo to GitHub.** (`.env`, `*.db`, and `.venv/` are gitignored — good.)

2. **Create the project on Railway:**
   - railway.app → *New Project* → *Deploy from GitHub repo* → pick this repo.
   - Railway detects the `Dockerfile` and builds automatically.

3. **Add Postgres:**
   - In the project → *New* → *Database* → *Add PostgreSQL*.
   - Railway sets `DATABASE_URL` on the DB service. Copy it into your bot service's
     variables (or reference it). The app auto-converts it to async (`asyncpg`).

4. **Set environment variables** on the bot service (Variables tab). At minimum:

   | Variable | Value |
   |---|---|
   | `BOT_TOKEN` | your BotFather token |
   | `OPENAI_API_KEY` | required (Whisper + TTS fallback) |
   | `ANTHROPIC_API_KEY` | optional (Claude tutor brain) |
   | `ELEVENLABS_API_KEY` | optional (native Russian voice) |
   | `ELEVENLABS_VOICE_ID` | `GN4wbsbejSnGSa1AzjH5` (Ekaterina) |
   | `ADMIN_IDS` | `991772249` |
   | `DATABASE_URL` | from the Postgres service |

   **Leave `WEBAPP_URL` unset** — the app auto-uses Railway's public domain
   (`RAILWAY_PUBLIC_DOMAIN`). Only set it if you attach a custom domain.

5. **Expose the domain:**
   - Bot service → *Settings* → *Networking* → *Generate Domain* (port `8080`).
   - This is the HTTPS URL the Mini App loads from. It's picked up automatically.

6. **Deploy.** Watch the logs — you should see:
   ```
   Mini App server on http://0.0.0.0:8080
   Rusya is running (LLM provider: ...)
   Run polling for bot @RuslyAI_bot
   ```

## Notes

- **Single instance only.** Long-polling must not run twice, or Telegram returns
  409 Conflict. Keep the bot service at 1 replica.
- **Postgres schema** is created automatically on first boot (`init_db`).
- **Costs** scale with usage (OpenAI/ElevenLabs per message); the 5-message free trial
  and the per-user rate limiter cap abuse.
