"""aiohttp server for the Telegram Mini App: static UI + a small authenticated JSON API."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from types import SimpleNamespace

from aiogram import Bot
from aiogram.types import LabeledPrice
from aiohttp import web

from app.config import settings
from app.db import (
    SessionMaker,
    cache_def,
    get_cached_def,
    get_or_create_user,
    get_stats,
    get_turn,
    get_words,
    set_turn_field,
)
from app.i18n import t
from app.plans import CURRENCY, DEFAULT_PLAN, PLANS
from app.prompts import LEVELS, PERSONAS
from app.services.coach import answer_followup, define_word, translate
from app.services.pronounce import score_voice
from app.textdiff import diff_parts
from app.webapp.auth import validate_init_data

log = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"
# Marketing landing page lives at the repo root (/website); the Docker image copies it in.
LANDING_FILE = Path(__file__).resolve().parent.parent.parent / "website" / "index.html"


@web.middleware
async def security_headers_middleware(request: web.Request, handler):
    response = await handler(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"] = "ALLOWALL"  # must stay embeddable in Telegram
    return response


@web.middleware
async def auth_middleware(request: web.Request, handler):
    if not request.path.startswith("/api/"):
        return await handler(request)

    header = request.headers.get("Authorization", "")
    init_data = header.removeprefix("tma ").strip() if header.startswith("tma ") else ""
    tg_user = validate_init_data(init_data, settings.bot_token)
    if tg_user is None:
        return web.json_response({"error": "unauthorized"}, status=401)

    request["tg_user"] = SimpleNamespace(
        id=tg_user["id"],
        username=tg_user.get("username"),
        first_name=tg_user.get("first_name"),
    )
    return await handler(request)


async def landing(request: web.Request) -> web.FileResponse:
    """Public marketing page at the root URL (the Instagram link)."""
    if LANDING_FILE.exists():
        return web.FileResponse(LANDING_FILE)
    return web.FileResponse(STATIC_DIR / "index.html")


async def mini_app(request: web.Request) -> web.FileResponse:
    """Telegram Mini App shell, served at /app (its /api calls are authenticated)."""
    return web.FileResponse(STATIC_DIR / "index.html")


async def api_me(request: web.Request) -> web.Response:
    async with SessionMaker() as session:
        user = await get_or_create_user(session, request["tg_user"])
        stats = await get_stats(session, user.id)
        words = await get_words(session, user.id, limit=200)

    return web.json_response(
        {
            "first_name": user.first_name,
            "ui_lang": user.ui_lang,
            "level": user.level,
            "persona": user.persona,
            "voice_replies": user.voice_replies,
            "streak": user.streak,
            "messages": stats["messages"],
            "messages_used": user.messages_used,
            "free_total": settings.free_total_messages,
            "premium": user.is_premium,
            "premium_until": user.premium_until.strftime("%d.%m.%Y") if user.is_premium else None,
            "premium_price": PLANS[DEFAULT_PLAN].price_label,
            "words": [{"word": w.word, "translation": w.translation} for w in words],
            "levels": LEVELS,
            "personas": [
                {"key": key, "label": cfg.get(user.ui_lang, cfg["en"])}
                for key, cfg in PERSONAS.items()
            ],
        }
    )


async def api_settings(request: web.Request) -> web.Response:
    try:
        data = await request.json()
    except Exception:
        return web.json_response({"error": "bad_request"}, status=400)
    if not isinstance(data, dict):
        return web.json_response({"error": "bad_request"}, status=400)
    async with SessionMaker() as session:
        user = await get_or_create_user(session, request["tg_user"])
        if data.get("level") in LEVELS:
            user.level = data["level"]
            user.level_locked = True  # hand-picked beats the tutor's silent estimate
        if data.get("persona") in PERSONAS:
            user.persona = data["persona"]
        if isinstance(data.get("voice_replies"), bool):
            user.voice_replies = data["voice_replies"]
        if data.get("ui_lang") in ("uz", "ru"):
            user.ui_lang = data["ui_lang"]
        await session.commit()
    return web.json_response({"ok": True})


async def api_invoice(request: web.Request) -> web.Response:
    bot: Bot = request.app["bot"]
    async with SessionMaker() as session:
        user = await get_or_create_user(session, request["tg_user"])

    if not settings.payments_enabled:
        return web.json_response({"error": "payments_disabled"}, status=503)

    plan = PLANS[DEFAULT_PLAN]
    title = t(f"plan_{plan.id}_title", user.ui_lang)
    link = await bot.create_invoice_link(
        title=title,
        description=t(f"plan_{plan.id}_desc", user.ui_lang),
        payload=plan.payload,
        provider_token=settings.payment_provider_token,
        currency=CURRENCY,
        prices=[LabeledPrice(label=title, amount=plan.amount)],
    )
    return web.json_response({"link": link})


MAX_WORD_LEN = 48
MAX_QUESTION_LEN = 300


async def _json_body(request: web.Request) -> dict:
    try:
        data = await request.json()
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


async def api_turn(request: web.Request) -> web.Response:
    """Payload for the panel behind Explain / Score / Text.

    Heavy parts (pronunciation scoring, translation) are produced on first open
    and cached on the turn row, so reopening a panel is instant and free.
    """
    view = request.query.get("v", "explain")
    try:
        turn_id = int(request.query.get("t", ""))
    except ValueError:
        return web.json_response({"error": "bad_request"}, status=400)

    async with SessionMaker() as session:
        user = await get_or_create_user(session, request["tg_user"])
        turn = await get_turn(session, turn_id, user.id)
        if turn is None:
            return web.json_response({"error": "not_found"}, status=404)

        payload = {
            "view": view,
            "ui_lang": user.ui_lang,
            "level": user.level,
            "is_voice": turn.is_voice,
            "prompt": turn.prompt,
            "user_text": turn.user_text,
            "reply": turn.reply,
            "correction": turn.correction,
            "explanation": turn.explanation,
            "diff": diff_parts(turn.user_text, turn.correction) if turn.correction else [],
        }

        if view == "score":
            payload["score"] = await _turn_score(request, session, user, turn)
        elif view == "translate":
            # Only when the student actually taps Translate — reading first,
            # translation second, and no LLM call for those who don't need it.
            payload["translation"] = await _turn_translation(session, user, turn)

    return web.json_response(payload)


async def _turn_score(request: web.Request, session, user, turn) -> dict | None:
    if turn.score_json:
        return json.loads(turn.score_json)
    if not turn.is_voice:
        return None

    # Re-download the voice note instead of having paid to score every message.
    audio = None
    if turn.voice_file_id:
        try:
            buffer = await request.app["bot"].download(turn.voice_file_id)
            audio = buffer.read()
        except Exception:
            log.exception("Could not re-download voice for turn %s", turn.id)

    try:
        score = await score_voice(audio, turn.user_text, user.level, user.ui_lang, turn.duration)
    except Exception:
        log.exception("Pronunciation scoring failed for turn %s", turn.id)
        return None
    await set_turn_field(session, turn, "score_json", json.dumps(score, ensure_ascii=False))
    return score


async def _turn_translation(session, user, turn) -> str:
    if turn.translation:
        return turn.translation
    try:
        text = await translate(turn.reply, user.ui_lang)
    except Exception:
        log.exception("Translation failed for turn %s", turn.id)
        return ""
    await set_turn_field(session, turn, "translation", text)
    return text


async def api_define(request: web.Request) -> web.Response:
    """Tap-a-word dictionary lookup, cached across all students."""
    data = await _json_body(request)
    word = str(data.get("word") or "").strip()[:MAX_WORD_LEN]
    context = str(data.get("context") or "").strip()[:500]
    if not word:
        return web.json_response({"error": "bad_request"}, status=400)

    async with SessionMaker() as session:
        user = await get_or_create_user(session, request["tg_user"])
        cached = await get_cached_def(session, word, user.ui_lang)
        if cached:
            return web.json_response(json.loads(cached))
        try:
            entry = await define_word(word, context, user.ui_lang)
        except Exception:
            log.exception("Word lookup failed for %r", word)
            return web.json_response({"error": "unavailable"}, status=503)
        await cache_def(session, word, user.ui_lang, json.dumps(entry, ensure_ascii=False))
    return web.json_response(entry)


async def api_followup(request: web.Request) -> web.Response:
    """Free-form question about a correction, asked from the Explain panel."""
    data = await _json_body(request)
    question = str(data.get("question") or "").strip()[:MAX_QUESTION_LEN]
    try:
        turn_id = int(data.get("turn_id"))
    except (TypeError, ValueError):
        return web.json_response({"error": "bad_request"}, status=400)
    if not question:
        return web.json_response({"error": "bad_request"}, status=400)

    async with SessionMaker() as session:
        user = await get_or_create_user(session, request["tg_user"])
        turn = await get_turn(session, turn_id, user.id)
        if turn is None:
            return web.json_response({"error": "not_found"}, status=404)
        try:
            answer = await answer_followup(
                question,
                turn.user_text,
                turn.correction,
                turn.explanation,
                user.level,
                user.ui_lang,
            )
        except Exception:
            log.exception("Follow-up failed for turn %s", turn_id)
            return web.json_response({"error": "unavailable"}, status=503)
    return web.json_response({"answer": answer})


def create_webapp(bot: Bot) -> web.Application:
    app = web.Application(middlewares=[security_headers_middleware, auth_middleware])
    app["bot"] = bot
    app.router.add_get("/", landing)
    app.router.add_get("/app", mini_app)
    app.router.add_get("/api/me", api_me)
    app.router.add_get("/api/turn", api_turn)
    app.router.add_post("/api/settings", api_settings)
    app.router.add_post("/api/invoice", api_invoice)
    app.router.add_post("/api/define", api_define)
    app.router.add_post("/api/followup", api_followup)
    return app


async def start_webapp(bot: Bot) -> web.AppRunner:
    runner = web.AppRunner(create_webapp(bot))
    await runner.setup()
    site = web.TCPSite(runner, settings.webapp_host, settings.port)
    await site.start()
    log.info("Mini App server on http://%s:%s", settings.webapp_host, settings.port)
    return runner
