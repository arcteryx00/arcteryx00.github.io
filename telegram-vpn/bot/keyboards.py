from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🛒 Управление VPN", callback_data="vpn_manage"),
    )
    builder.row(
        InlineKeyboardButton(text="👥 Пригласи друга", callback_data="referral"),
        InlineKeyboardButton(text="🆘 Помощь", callback_data="help"),
    )
    return builder.as_markup()


def vpn_manage_menu(has_subscription: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if has_subscription:
        builder.row(
            InlineKeyboardButton(text="⚙️ Настроить VPN", callback_data="setup_vpn"),
        )
        builder.row(
            InlineKeyboardButton(text="🔗 Ссылка подписки", callback_data="sub_link"),
            InlineKeyboardButton(text="📋 Ключ VLESS", callback_data="vless_key"),
        )
        builder.row(
            InlineKeyboardButton(text="📊 Статус подписки", callback_data="sub_status"),
        )
    else:
        builder.row(
            InlineKeyboardButton(
                text="🎁 Активировать пробный период",
                callback_data="activate_trial",
            ),
        )
    builder.row(InlineKeyboardButton(text="◀️ Главное меню", callback_data="main_menu"))
    return builder.as_markup()


def setup_platform_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📱 Android", callback_data="setup_android"),
        InlineKeyboardButton(text="🍎 iOS", callback_data="setup_ios"),
    )
    builder.row(
        InlineKeyboardButton(text="💻 Windows", callback_data="setup_windows"),
        InlineKeyboardButton(text="🖥 macOS", callback_data="setup_macos"),
    )
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data="vpn_manage"))
    return builder.as_markup()


def back_to_vpn() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data="vpn_manage"))
    return builder.as_markup()


def back_to_main() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu"))
    return builder.as_markup()
