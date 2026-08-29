from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from config import Settings
from database import Database
from xray_manager import XrayManager

router = Router()


def _is_admin(user_id: int, settings: Settings) -> bool:
    return user_id in settings.admin_ids


@router.message(Command("admin"))
async def cmd_admin(message: Message, settings: Settings) -> None:
    if not _is_admin(message.from_user.id, settings):
        await message.answer("⛔ Команда только для администратора.")
        return

    await message.answer(
        "🛠 <b>Админ-панель</b>\n\n"
        "/users — список пользователей\n"
        "/disable &lt;telegram_id&gt; — отключить\n"
        "/enable &lt;telegram_id&gt; — включить\n"
        "/delete &lt;telegram_id&gt; — удалить\n"
        "/extend &lt;telegram_id&gt; &lt;days&gt; — продлить подписку\n"
        "/stats — статистика"
    )


@router.message(Command("users"))
async def cmd_users(message: Message, db: Database, settings: Settings) -> None:
    if not _is_admin(message.from_user.id, settings):
        return

    users = db.list_users()
    if not users:
        await message.answer("Пользователей пока нет.")
        return

    lines = []
    for user in users:
        status = "✅" if user.is_subscription_active() else "❌"
        name = user.username or "—"
        expires = user.expires_at[:10] if user.expires_at else "—"
        lines.append(
            f"{status} <code>{user.telegram_id}</code> @{name} | до {expires} | ref:{user.referrals_count}"
        )

    await message.answer(
        f"👥 <b>Пользователи ({len(users)})</b>\n\n" + "\n".join(lines)
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message, db: Database, settings: Settings) -> None:
    if not _is_admin(message.from_user.id, settings):
        return

    users = db.list_users()
    active = sum(1 for user in users if user.is_active)
    await message.answer(
        f"📈 <b>Статистика</b>\n\n"
        f"Всего: {len(users)} / {settings.max_users}\n"
        f"Активных: {active}\n"
        f"Отключённых: {len(users) - active}"
    )


@router.message(Command("disable"))
async def cmd_disable(
    message: Message,
    db: Database,
    settings: Settings,
    xray: XrayManager,
) -> None:
    if not _is_admin(message.from_user.id, settings):
        return

    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Использование: /disable <telegram_id>")
        return

    telegram_id = int(parts[1])
    if not db.set_user_active(telegram_id, False):
        await message.answer("Пользователь не найден.")
        return

    xray.sync_clients(db.get_active_uuids())
    await message.answer(f"⛔ Пользователь {telegram_id} отключён.")


@router.message(Command("enable"))
async def cmd_enable(
    message: Message,
    db: Database,
    settings: Settings,
    xray: XrayManager,
) -> None:
    if not _is_admin(message.from_user.id, settings):
        return

    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Использование: /enable <telegram_id>")
        return

    telegram_id = int(parts[1])
    if not db.set_user_active(telegram_id, True):
        await message.answer("Пользователь не найден.")
        return

    xray.sync_clients(db.get_active_uuids())
    await message.answer(f"✅ Пользователь {telegram_id} включён.")


@router.message(Command("delete"))
async def cmd_delete(
    message: Message,
    db: Database,
    settings: Settings,
    xray: XrayManager,
) -> None:
    if not _is_admin(message.from_user.id, settings):
        return

    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Использование: /delete <telegram_id>")
        return

    telegram_id = int(parts[1])
    if not db.delete_user(telegram_id):
        await message.answer("Пользователь не найден.")
        return

    xray.sync_clients(db.get_active_uuids())
    await message.answer(f"🗑 Пользователь {telegram_id} удалён.")


@router.message(Command("extend"))
async def cmd_extend(
    message: Message,
    db: Database,
    settings: Settings,
    xray: XrayManager,
) -> None:
    if not _is_admin(message.from_user.id, settings):
        return

    parts = message.text.split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        await message.answer("Использование: /extend <telegram_id> <days>")
        return

    telegram_id = int(parts[1])
    days = int(parts[2])
    user = db.get_user_by_telegram_id(telegram_id)
    if user is None:
        await message.answer("Пользователь не найден.")
        return

    db.extend_subscription(telegram_id, days)
    xray.sync_clients(db.get_active_uuids())
    user = db.get_user_by_telegram_id(telegram_id)
    await message.answer(
        f"✅ Подписка пользователя {telegram_id} продлена на {days} дн.\n"
        f"Действует до: {user.expires_at[:10]}"
    )
