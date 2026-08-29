import json
import sqlite3
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class User:
    id: int
    telegram_id: int
    username: str | None
    vless_uuid: str
    is_active: bool
    traffic_limit_gb: int
    created_at: str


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
                    is_active INTEGER NOT NULL DEFAULT 1,
                    traffic_limit_gb INTEGER NOT NULL DEFAULT 100,
                    created_at TEXT NOT NULL
                )
                """
            )

    def _row_to_user(self, row: sqlite3.Row) -> User:
        return User(
            id=row["id"],
            telegram_id=row["telegram_id"],
            username=row["username"],
            vless_uuid=row["vless_uuid"],
            is_active=bool(row["is_active"]),
            traffic_limit_gb=row["traffic_limit_gb"],
            created_at=row["created_at"],
        )

    def get_user_by_telegram_id(self, telegram_id: int) -> User | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE telegram_id = ?",
                (telegram_id,),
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
    ) -> User:
        now = datetime.now(timezone.utc).isoformat()
        vless_uuid = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (telegram_id, username, vless_uuid, traffic_limit_gb, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (telegram_id, username, vless_uuid, traffic_limit_gb, now),
            )
            row = conn.execute(
                "SELECT * FROM users WHERE telegram_id = ?",
                (telegram_id,),
            ).fetchone()
        return self._row_to_user(row)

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
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT vless_uuid FROM users WHERE is_active = 1"
            ).fetchall()
        return [row["vless_uuid"] for row in rows]
