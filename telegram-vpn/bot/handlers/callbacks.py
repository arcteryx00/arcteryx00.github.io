from aiogram import F, Router
from aiogram.types import CallbackQuery

from config import Settings
from database import Database
from keyboards import (
    back_to_main,
    back_to_vpn,
    main_menu,
    setup_platform_menu,
    vpn_manage_menu,
)
from texts import SETUP_TEXTS, help_text, referral_text, subscription_status, welcome_text
from xray_manager import XrayManager

router = Router()


@router.callback_query(F.data == "main_menu")
async def cb_main_menu(callback: CallbackQuery, settings: Settings) -> None:
    await callback.message.edit_text(
        welcome_text(settings),
        reply_markup=main_menu(),
    )
    await callback.answer()


@router.callback_query(F.data == "vpn_manage")
async def cb_vpn_manage(callback: CallbackQuery, db: Database) -> None:
    user = db.get_user_by_telegram_id(callback.from_user.id)
    if user is None:
        await callback.answer("Сначала /start", show_alert=True)
        return

    has_sub = user.is_subscription_active()
    await callback.message.edit_text(
        "🛒 <b>Управление VPN</b>\n\n"
        + ("✅ Подписка активна" if has_sub else "⛔ Подписка не активна"),
        reply_markup=vpn_manage_menu(has_sub),
    )
    await callback.answer()


@router.callback_query(F.data == "activate_trial")
async def cb_activate_trial(
    callback: CallbackQuery,
    db: Database,
    settings: Settings,
    xray: XrayManager,
) -> None:
    user = db.get_user_by_telegram_id(callback.from_user.id)
    if user is None:
        await callback.answer("Сначала /start", show_alert=True)
        return

    if user.is_subscription_active():
        await callback.answer("Подписка уже активна", show_alert=True)
        return

    db.activate_trial(callback.from_user.id, settings.trial_days)
    xray.sync_clients(db.get_active_uuids())
    user = db.get_user_by_telegram_id(callback.from_user.id)

    await callback.message.edit_text(
        f"🎁 <b>Пробный период активирован!</b>\n\n"
        f"Доступ на <b>{settings.trial_days} дня</b>.\n"
        f"Действует до: <b>{user.expires_at[:10]}</b>\n\n"
        "Теперь нажмите «⚙️ Настроить VPN» для подключения.",
        reply_markup=vpn_manage_menu(True),
    )
    await callback.answer("Пробный период активирован!")


@router.callback_query(F.data == "sub_status")
async def cb_sub_status(callback: CallbackQuery, db: Database, settings: Settings) -> None:
    user = db.get_user_by_telegram_id(callback.from_user.id)
    if user is None:
        await callback.answer("Сначала /start", show_alert=True)
        return

    await callback.message.edit_text(
        subscription_status(user, settings),
        reply_markup=back_to_vpn(),
    )
    await callback.answer()


@router.callback_query(F.data == "sub_link")
async def cb_sub_link(callback: CallbackQuery, db: Database, settings: Settings) -> None:
    user = db.get_user_by_telegram_id(callback.from_user.id)
    if user is None or not user.is_subscription_active():
        await callback.answer("Подписка не активна", show_alert=True)
        return

    url = f"{settings.subscription_base_url}/sub/{user.subscription_token}"
    await callback.message.edit_text(
        "🔗 <b>Ссылка подписки</b>\n\n"
        "Скопируйте и вставьте в VPN-клиент (Happ, Hiddify, v2rayNG):\n\n"
        f"<code>{url}</code>\n\n"
        "💡 Подписка обновляется автоматически каждые 12 часов.",
        reply_markup=back_to_vpn(),
    )
    await callback.answer()


@router.callback_query(F.data == "vless_key")
async def cb_vless_key(
    callback: CallbackQuery,
    db: Database,
    settings: Settings,
    xray: XrayManager,
) -> None:
    user = db.get_user_by_telegram_id(callback.from_user.id)
    if user is None or not user.is_subscription_active():
        await callback.answer("Подписка не активна", show_alert=True)
        return

    label = callback.from_user.username or str(callback.from_user.id)
    link = xray.build_vless_link(user.vless_uuid, f"{settings.bot_name}-{label}")
    await callback.message.edit_text(
        "📋 <b>VLESS ключ</b>\n\n"
        f"<code>{link}</code>\n\n"
        "Скопируйте и импортируйте в VPN-клиент.",
        reply_markup=back_to_vpn(),
    )
    await callback.answer()


@router.callback_query(F.data == "setup_vpn")
async def cb_setup_vpn(callback: CallbackQuery, db: Database) -> None:
    user = db.get_user_by_telegram_id(callback.from_user.id)
    if user is None or not user.is_subscription_active():
        await callback.answer("Сначала активируйте подписку", show_alert=True)
        return

    await callback.message.edit_text(
        "⚙️ <b>Настройка VPN</b>\n\nВыберите вашу платформу:",
        reply_markup=setup_platform_menu(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("setup_"))
async def cb_setup_platform(callback: CallbackQuery) -> None:
    platform = callback.data.removeprefix("setup_")
    text = SETUP_TEXTS.get(platform)
    if text is None:
        await callback.answer()
        return

    await callback.message.edit_text(text, reply_markup=back_to_vpn())
    await callback.answer()


@router.callback_query(F.data == "referral")
async def cb_referral(callback: CallbackQuery, db: Database, settings: Settings) -> None:
    user = db.get_user_by_telegram_id(callback.from_user.id)
    if user is None:
        await callback.answer("Сначала /start", show_alert=True)
        return

    await callback.message.edit_text(
        referral_text(settings, user, settings.bot_username),
        reply_markup=main_menu(),
    )
    await callback.answer()


@router.callback_query(F.data == "help")
async def cb_help(callback: CallbackQuery, settings: Settings) -> None:
    await callback.message.edit_text(
        help_text(settings),
        reply_markup=main_menu(),
    )
    await callback.answer()
