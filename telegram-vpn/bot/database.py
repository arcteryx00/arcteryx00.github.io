import os
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path


@dataclass
class User:
    id: int
    telegram_id: int
    username: str | None
    vless_uuid: str
    subscription_token: str
    referral_code: str
    referred_by: int | None
    referrals_count: int
    is_active: bool
    plan: str
    traffic_limit_gb: int
    expires_at: str | None
    created_at: str

    def is_subscription_active(self) -> bool:
        if not self.is_active:
            return False
        if not self.expires_at:
            return False
        expires = datetime.fromisoformat(self.expires_at)
        return expires > datetime.now(timezone.utc)

    def days_left(self) -> int:
        if not self.expires_at:
            return 0
        expires = datetime.fromisoformat(self.expires_at)
        delta = expires - datetime.now(timezone.utc)
        return max(0, delta.days)


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    username TEXT,
                    vless_uuid TEXT UNIQUE NOT NULL,
                    subscription_token TEXT UNIQUE NOT NULL,
                    referral_code TEXT UNIQUE NOT NULL,
                    referred_by INTEGER,
                    referrals_count INTEGER NOT NULL DEFAULT 0,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    plan TEXT NOT NULL DEFAULT 'trial',
                    traffic_limit_gb INTEGER NOT NULL DEFAULT 100,
                    expires_at TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            self._migrate_columns(conn)

    def _migrate_columns(self, conn: sqlite3.Connection) -> None:
        columns = {
            row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()
        }
        migrations = {
            "subscription_token": "TEXT",
            "referral_code": "TEXT",
            "referred_by": "INTEGER",
            "referrals_count": "INTEGER NOT NULL DEFAULT 0",
            "plan": "TEXT NOT NULL DEFAULT 'trial'",
            "expires_at": "TEXT",
        }
        for name, col_type in migrations.items():
            if name not in columns:
                conn.execute(f"ALTER TABLE users ADD COLUMN {name} {col_type}")

        rows = conn.execute(
            "SELECT id FROM users WHERE subscription_token IS NULL OR referral_code IS NULL"
        ).fetchall()
        for row in rows:
            conn.execute(
                """
                UPDATE users
                SET subscription_token = ?, referral_code = ?
                WHERE id = ?
                """,
                (secrets.token_urlsafe(16), secrets.token_hex(4), row["id"]),
            )

    def _row_to_user(self, row: sqlite3.Row) -> User:
        return User(
            id=row["id"],
            telegram_id=row["telegram_id"],
            username=row["username"],
            vless_uuid=row["vless_uuid"],
            subscription_token=row["subscription_token"],
            referral_code=row["referral_code"],
            referred_by=row["referred_by"],
            referrals_count=row["referrals_count"],
            is_active=bool(row["is_active"]),
            plan=row["plan"],
            traffic_limit_gb=row["traffic_limit_gb"],
            expires_at=row["expires_at"],
            created_at=row["created_at"],
        )

    def get_user_by_telegram_id(self, telegram_id: int) -> User | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE telegram_id = ?",
                (telegram_id,),
            ).fetchone()
        return self._row_to_user(row) if row else None

    def get_user_by_token(self, token: str) -> User | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE subscription_token = ?",
                (token,),
            ).fetchone()
        return self._row_to_user(row) if row else None

    def get_user_by_referral_code(self, code: str) -> User | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE referral_code = ?",
                (code,),
            ).fetchone()
        return self._row_to_user(row) if row else None

    def count_users(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()
        return int(row["cnt"])

    def list_users(self) -> list[User]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM users ORDER BY created_at DESC"
            ).fetchall()
        return [self._row_to_user(row) for row in rows]

    def create_user(
        self,
        telegram_id: int,
        username: str | None,
        traffic_limit_gb: int,
        trial_days: int,
        referred_by: int | None = None,
    ) -> User:
        now = datetime.now(timezone.utc)
        vless_uuid = str(uuid.uuid4())
        subscription_token = secrets.token_urlsafe(16)
        referral_code = secrets.token_hex(4)

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (
                    telegram_id, username, vless_uuid, subscription_token,
                    referral_code, referred_by, traffic_limit_gb,
                    plan, expires_at, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'trial', ?, ?)
                """,
                (
                    telegram_id,
                    username,
                    vless_uuid,
                    subscription_token,
                    referral_code,
                    referred_by,
                    traffic_limit_gb,
                    (now + timedelta(days=trial_days)).isoformat(),
                    now.isoformat(),
                ),
            )
            if referred_by:
                conn.execute(
                    """
                    UPDATE users
                    SET referrals_count = referrals_count + 1
                    WHERE telegram_id = ?
                    """,
                    (referred_by,),
                )
            row = conn.execute(
                "SELECT * FROM users WHERE telegram_id = ?",
                (telegram_id,),
            ).fetchone()
        return self._row_to_user(row)

    def extend_subscription(self, telegram_id: int, days: int) -> None:
        user = self.get_user_by_telegram_id(telegram_id)
        if user is None:
            return

        now = datetime.now(timezone.utc)
        if user.expires_at and user.is_subscription_active():
            base = datetime.fromisoformat(user.expires_at)
        else:
            base = now

        new_expires = (base + timedelta(days=days)).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE users
                SET expires_at = ?, is_active = 1
                WHERE telegram_id = ?
                """,
                (new_expires, telegram_id),
            )

    def activate_trial(self, telegram_id: int, trial_days: int) -> bool:
        user = self.get_user_by_telegram_id(telegram_id)
        if user is None or user.is_subscription_active():
            return False

        now = datetime.now(timezone.utc)
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE users
                SET expires_at = ?, plan = 'trial', is_active = 1
                WHERE telegram_id = ?
                """,
                ((now + timedelta(days=trial_days)).isoformat(), telegram_id),
            )
        return True

    def set_user_active(self, telegram_id: int, is_active: bool) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                "UPDATE users SET is_active = ? WHERE telegram_id = ?",
                (int(is_active), telegram_id),
            )
        return cursor.rowcount > 0

    def delete_user(self, telegram_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM users WHERE telegram_id = ?",
                (telegram_id,),
            )
        return cursor.rowcount > 0

    def get_active_uuids(self) -> list[str]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT vless_uuid FROM users
                WHERE is_active = 1 AND expires_at IS NOT NULL AND expires_at > ?
                """,
                (now,),
            ).fetchall()
        return [row["vless_uuid"] for row in rows]
