"""aiohttp server for the Telegram Mini App: static UI + a small authenticated JSON API."""
from __future__ import annotations

import logging
from pathlib import Path
from types import SimpleNamespace

from aiogram import Bot
from aiogram.types import LabeledPrice
from aiohttp import web

from app.config import settings
from app.db import SessionMaker, get_or_create_user, get_stats, get_words
from app.i18n import t
from app.plans import DEFAULT_PLAN, PLANS
from app.prompts import LEVELS, PERSONAS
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
            "premium_price": PLANS[DEFAULT_PLAN].stars,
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

    plan = PLANS[DEFAULT_PLAN]
    title = t(f"plan_{plan.id}_title", user.ui_lang)
    link = await bot.create_invoice_link(
        title=title,
        description=t(f"plan_{plan.id}_desc", user.ui_lang),
        payload=plan.payload,
        currency="XTR",
        prices=[LabeledPrice(label=title, amount=plan.stars)],
    )
    return web.json_response({"link": link})


def create_webapp(bot: Bot) -> web.Application:
    app = web.Application(middlewares=[security_headers_middleware, auth_middleware])
    app["bot"] = bot
    app.router.add_get("/", landing)
    app.router.add_get("/app", mini_app)
    app.router.add_get("/api/me", api_me)
    app.router.add_post("/api/settings", api_settings)
    app.router.add_post("/api/invoice", api_invoice)
    return app


async def start_webapp(bot: Bot) -> web.AppRunner:
    runner = web.AppRunner(create_webapp(bot))
    await runner.setup()
    site = web.TCPSite(runner, settings.webapp_host, settings.port)
    await site.start()
    log.info("Mini App server on http://%s:%s", settings.webapp_host, settings.port)
    return runner
