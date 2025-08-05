import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, ADMINS
from data import init_db
from data.admin import admin_control
from handler.user.start import router as start_router
from handler.user.profile import router as profile_router
from handler.user.submit_account import router as submit_account_router

from handler.admin.panel import router as admin_panel_router

from handler.chats.handler import router as chats_handler_router
from logger import setup_logger
from utils import set_default_commands

logger = setup_logger("bot")


async def main():
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    dp.include_routers(
        start_router,
        profile_router,
        submit_account_router,
        admin_panel_router,
        chats_handler_router,
    )

    logger.info("Инициализация базы данных...")
    await init_db()

    logger.info(f"Бот(@{(await bot.get_me()).username}) запущен. Ожидание сообщений...")

    try:
        for admin_id in ADMINS:
            await admin_control(admin_id, "add")
            
        await set_default_commands(bot)
        await dp.start_polling(bot)
    except Exception as e:
        logger.exception(f"Произошла ошибка: {e}")
    finally:
        await bot.session.close()
        logger.info("Бот остановлен.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Завершение по команде пользователя.")
