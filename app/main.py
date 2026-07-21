import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, MenuButtonWebApp, WebAppInfo

from app.config import settings
from app.db import init_db
from app.handlers import routers
from app.middlewares import ThrottleMiddleware, UserMiddleware
from app.services.reminders import nudge_loop
from app.webapp.server import start_webapp

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

COMMANDS = [
    BotCommand(command="start", description="Boshlash / Начать"),
    BotCommand(command="app", description="Ilova / Приложение 📱"),
    BotCommand(command="settings", description="Sozlamalar / Настройки"),
    BotCommand(command="words", description="So'zlar / Слова"),
    BotCommand(command="stats", description="Natijalar / Прогресс"),
    BotCommand(command="premium", description="Premium ⭐"),
]


async def main() -> None:
    await init_db()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    # Throttle first (outermost) so floods are dropped before any DB / LLM work.
    dp.message.middleware(ThrottleMiddleware())

    middleware = UserMiddleware()
    dp.message.middleware(middleware)
    dp.callback_query.middleware(middleware)
    dp.pre_checkout_query.middleware(middleware)

    for router in routers:
        dp.include_router(router)

    await bot.set_my_commands(COMMANDS)

    runner = await start_webapp(bot)
    if settings.public_webapp_url:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text="App", web_app=WebAppInfo(url=settings.public_webapp_url)
            )
        )

    nudge_task = asyncio.create_task(nudge_loop(bot)) if settings.nudges_enabled else None

    logging.info("Rusya is running (LLM provider: %s)", settings.llm_provider)
    try:
        await dp.start_polling(bot)
    finally:
        if nudge_task:
            nudge_task.cancel()
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
