import re

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

from config import Settings
from database import Database
from keyboards import main_menu, vpn_manage_menu
from texts import help_text, welcome_text
from xray_manager import XrayManager

router = Router()
REF_PATTERN = re.compile(r"^ref_([a-f0-9]+)$", re.IGNORECASE)


async def _ensure_user(
    message: Message,
    db: Database,
    settings: Settings,
    xray: XrayManager,
) -> tuple:
    user = db.get_user_by_telegram_id(message.from_user.id)
    if user is not None:
        return user, False

    if db.count_users() >= settings.max_users:
        await message.answer("❌ Лимит пользователей исчерпан.")
        return None, False

    referred_by = None
    if message.text:
        parts = message.text.split(maxsplit=1)
        if len(parts) == 2:
            match = REF_PATTERN.match(parts[1])
            if match:
                referrer = db.get_user_by_referral_code(match.group(1))
                if referrer and referrer.telegram_id != message.from_user.id:
                    referred_by = referrer.telegram_id

    user = db.create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        traffic_limit_gb=settings.default_traffic_gb,
        trial_days=settings.trial_days,
        referred_by=referred_by,
    )

    if referred_by:
        db.extend_subscription(referred_by, settings.referral_bonus_days)
        xray.sync_clients(db.get_active_uuids())

    xray.sync_clients(db.get_active_uuids())
    return user, referred_by is not None


async def _show_main_menu(message: Message, settings: Settings) -> None:
    await message.answer(
        welcome_text(settings),
        reply_markup=main_menu(),
    )


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    db: Database,
    settings: Settings,
    xray: XrayManager,
) -> None:
    user, invited = await _ensure_user(message, db, settings, xray)
    if user is None:
        return

    if invited:
        await message.answer(
            f"🎁 Вы зарегистрировались по приглашению!\n"
            f"Вам доступен пробный период <b>{settings.trial_days} дня</b>."
        )

    await _show_main_menu(message, settings)


@router.message(Command("subscriptions"))
async def cmd_subscriptions(message: Message, db: Database, settings: Settings) -> None:
    user = db.get_user_by_telegram_id(message.from_user.id)
    if user is None:
        await message.answer("Нажмите /start для регистрации.")
        return

    has_sub = user.is_subscription_active()
    await message.answer(
        "🛒 <b>Управление VPN</b>\n\n"
        + ("Подписка активна ✅" if has_sub else "Подписка не активна ⛔"),
        reply_markup=vpn_manage_menu(has_sub),
    )


@router.message(Command("referral"))
async def cmd_referral(message: Message, db: Database, settings: Settings) -> None:
    from texts import referral_text

    user = db.get_user_by_telegram_id(message.from_user.id)
    if user is None:
        await message.answer("Нажмите /start для регистрации.")
        return

    await message.answer(
        referral_text(settings, user, settings.bot_username),
        reply_markup=main_menu(),
    )


@router.message(Command("help"))
async def cmd_help(message: Message, settings: Settings) -> None:
    await message.answer(help_text(settings), reply_markup=main_menu())
