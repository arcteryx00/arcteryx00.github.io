import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from config import load_settings
from database import Database
from handlers import admin, callbacks, user
from subscription_server import start_subscription_server
from xray_manager import XrayManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

BOT_COMMANDS = [
    BotCommand(command="start", description="🏠 Главное меню"),
    BotCommand(command="subscriptions", description="🛒 Управление VPN"),
    BotCommand(command="referral", description="👥 Пригласи друга"),
    BotCommand(command="help", description="🆘 Помощь"),
]


async def main() -> None:
    settings = load_settings()
    db = Database(settings.database_path)
    xray = XrayManager(settings)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await bot.set_my_commands(BOT_COMMANDS)

    me = await bot.get_me()
    if settings.bot_username == "your_bot" and me.username:
        logger.info("Bot username: @%s", me.username)

    dp = Dispatcher()
    dp.workflow_data.update(db=db, settings=settings, xray=xray)

    dp.include_router(user.router)
    dp.include_router(callbacks.router)
    dp.include_router(admin.router)

    sub_runner = await start_subscription_server(db, xray, settings)

    logger.info("Bot started: %s. Admins: %s", settings.bot_name, settings.admin_ids)
    try:
        await dp.start_polling(bot)
    finally:
        await sub_runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
