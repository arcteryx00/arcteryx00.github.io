from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from config import Settings
from database import Database
from xray_manager import XrayManager

router = Router()


def _format_user_card(user, link: str) -> str:
    status = "активен" if user.is_active else "отключён"
    return (
        "🔐 <b>Ваш VPN доступ</b>\n\n"
        f"Статус: <b>{status}</b>\n"
        f"Лимит трафика: <b>{user.traffic_limit_gb} GB</b>\n\n"
        "<b>VLESS ссылка:</b>\n"
        f"<code>{link}</code>\n\n"
        "Скопируйте ссылку и вставьте в клиент:\n"
        "• Android — v2rayNG, NekoBox\n"
        "• iOS — Streisand, V2Box\n"
        "• Windows — v2rayN, Hiddify\n"
        "• macOS — V2Box, FoXray"
    )


@router.message(CommandStart())
async def cmd_start(message: Message, db: Database, settings: Settings) -> None:
    user = db.get_user_by_telegram_id(message.from_user.id)

    if user is None:
        if db.count_users() >= settings.max_users:
            await message.answer(
                "❌ Лимит пользователей исчерпан. Обратитесь к администратору."
            )
            return

        user = db.create_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            traffic_limit_gb=settings.default_traffic_gb,
        )
        xray = XrayManager(settings)
        xray.sync_clients(db.get_active_uuids())

    await message.answer(
        "👋 Добро пожаловать в ваш личный VPN!\n\n"
        "Команды:\n"
        "/config — получить VLESS-ссылку\n"
        "/status — статус доступа\n"
        "/help — справка"
    )


@router.message(Command("config"))
async def cmd_config(
    message: Message,
    db: Database,
    settings: Settings,
    xray: XrayManager,
) -> None:
    user = db.get_user_by_telegram_id(message.from_user.id)
    if user is None:
        await message.answer("Сначала нажмите /start")
        return

    if not user.is_active:
        await message.answer("❌ Ваш доступ отключён. Обратитесь к администратору.")
        return

    label = message.from_user.username or str(message.from_user.id)
    link = xray.build_vless_link(user.vless_uuid, f"tg-{label}")
    await message.answer(_format_user_card(user, link))


@router.message(Command("status"))
async def cmd_status(message: Message, db: Database) -> None:
    user = db.get_user_by_telegram_id(message.from_user.id)
    if user is None:
        await message.answer("Сначала нажмите /start")
        return

    status = "✅ Активен" if user.is_active else "⛔ Отключён"
    await message.answer(
        f"📊 <b>Статус аккаунта</b>\n\n"
        f"Статус: {status}\n"
        f"Лимит: {user.traffic_limit_gb} GB\n"
        f"Создан: {user.created_at[:10]}"
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "ℹ️ <b>Справка</b>\n\n"
        "Этот бот выдаёт персональную VLESS-ссылку для подключения к вашему VPN.\n\n"
        "<b>Как подключиться:</b>\n"
        "1. Установите VPN-клиент (v2rayNG, Hiddify, NekoBox и т.д.)\n"
        "2. Нажмите /config и скопируйте ссылку\n"
        "3. В клиенте выберите «Импорт из буфера»\n"
        "4. Подключитесь\n\n"
        "Протокол: VLESS + Reality (маскируется под обычный HTTPS)"
    )
