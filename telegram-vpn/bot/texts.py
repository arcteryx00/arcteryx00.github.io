from datetime import datetime

from config import Settings
from database import User


def welcome_text(settings: Settings) -> str:
    return (
        f"⚡️ <b>{settings.bot_name}</b>\n\n"
        "Неблокируемый VPN на протоколе <b>VLESS + Reality</b>.\n"
        f"🎁 Пробный период — <b>{settings.trial_days} дня</b> бесплатно.\n\n"
        "Выберите действие в меню ниже 👇"
    )


def subscription_status(user: User, settings: Settings) -> str:
    if not user.is_subscription_active():
        return (
            "⛔ <b>Подписка не активна</b>\n\n"
            "Активируйте пробный период или обратитесь к администратору."
        )

    expires = user.expires_at[:10] if user.expires_at else "—"
    days_left = user.days_left()
    plan = "Пробная" if user.plan == "trial" else "Активная"

    return (
        "📊 <b>Статус подписки</b>\n\n"
        f"План: <b>{plan}</b>\n"
        f"Статус: <b>{'✅ Активна' if user.is_active else '⛔ Отключена'}</b>\n"
        f"Действует до: <b>{expires}</b>\n"
        f"Осталось: <b>{days_left} дн.</b>\n"
        f"Лимит трафика: <b>{user.traffic_limit_gb} GB</b>"
    )


def referral_text(settings: Settings, user: User, bot_username: str) -> str:
    link = f"https://t.me/{bot_username}?start=ref_{user.referral_code}"
    return (
        "👥 <b>Пригласи друга</b>\n\n"
        f"За каждого друга — <b>+{settings.referral_bonus_days} дня</b> к подписке.\n\n"
        f"Ваша ссылка:\n<code>{link}</code>\n\n"
        f"Приглашено: <b>{user.referrals_count}</b>"
    )


SETUP_TEXTS = {
    "android": (
        "📱 <b>Настройка на Android</b>\n\n"
        "1. Установите <b>Happ</b> или <b>v2rayNG</b> из Google Play\n"
        "2. В боте нажмите «🔗 Ссылка подписки» и скопируйте URL\n"
        "3. В приложении: ➕ → «Импорт из буфера» или «Добавить подписку»\n"
        "4. Нажмите подключение ▶️\n\n"
        "💡 Рекомендуем <b>Happ</b> — стабильнее работает с VLESS Reality."
    ),
    "ios": (
        "🍎 <b>Настройка на iOS</b>\n\n"
        "1. Установите <b>Happ</b> или <b>Streisand</b> из App Store\n"
        "2. Скопируйте ссылку подписки из бота\n"
        "3. Откройте приложение → «Добавить подписку»\n"
        "4. Разрешите VPN-профиль и подключитесь\n\n"
        "💡 Если не работает — попробуйте импорт VLESS-ключа напрямую."
    ),
    "windows": (
        "💻 <b>Настройка на Windows</b>\n\n"
        "1. Скачайте <b>Hiddify</b> или <b>v2rayN</b>\n"
        "2. Скопируйте ссылку подписки из бота\n"
        "3. В приложении: «Импорт по URL» или «Из буфера обмена»\n"
        "4. Выберите сервер и подключитесь"
    ),
    "macos": (
        "🖥 <b>Настройка на macOS</b>\n\n"
        "1. Установите <b>Hiddify</b> или <b>V2Box</b>\n"
        "2. Скопируйте ссылку подписки из бота\n"
        "3. Импортируйте подписку в приложение\n"
        "4. Подключитесь к серверу"
    ),
}


def help_text(settings: Settings) -> str:
    return (
        "🆘 <b>Помощь</b>\n\n"
        f"<b>{settings.bot_name}</b> — личный VPN через Telegram.\n\n"
        "<b>Как подключиться:</b>\n"
        "1. «Управление VPN» → активируйте пробный период\n"
        "2. «Настроить VPN» → выберите вашу платформу\n"
        "3. Скопируйте ссылку подписки в VPN-клиент\n\n"
        "<b>Команды:</b>\n"
        "/start — главное меню\n"
        "/subscriptions — управление VPN\n"
        "/referral — пригласить друга\n"
        "/help — эта справка\n\n"
        "Протокол: VLESS + Reality"
    )
