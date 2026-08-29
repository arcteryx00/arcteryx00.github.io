import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import load_settings
from database import Database
from handlers import admin, user
from xray_manager import XrayManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    settings = load_settings()
    db = Database(settings.database_path)
    xray = XrayManager(settings)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.workflow_data.update(db=db, settings=settings, xray=xray)

    dp.include_router(user.router)
    dp.include_router(admin.router)

    logger.info("Bot started. Admins: %s", settings.admin_ids)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
