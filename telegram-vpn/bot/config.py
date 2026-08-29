import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_ids: list[int]
    server_ip: str
    server_port: int
    vless_uuid: str
    reality_public_key: str
    reality_private_key: str
    reality_short_id: str
    reality_sni: str
    reality_fingerprint: str
    xray_config_path: Path
    database_path: Path
    max_users: int
    default_traffic_gb: int


def _parse_admin_ids(raw: str) -> list[int]:
    if not raw.strip():
        return []
    return [int(item.strip()) for item in raw.split(",") if item.strip()]


def load_settings() -> Settings:
    bot_token = os.getenv("BOT_TOKEN", "")
    if not bot_token:
        raise ValueError("BOT_TOKEN is required")

    return Settings(
        bot_token=bot_token,
        admin_ids=_parse_admin_ids(os.getenv("ADMIN_IDS", "")),
        server_ip=os.getenv("SERVER_IP", "127.0.0.1"),
        server_port=int(os.getenv("SERVER_PORT", "443")),
        vless_uuid=os.getenv("VLESS_UUID", ""),
        reality_public_key=os.getenv("REALITY_PUBLIC_KEY", ""),
        reality_private_key=os.getenv("REALITY_PRIVATE_KEY", ""),
        reality_short_id=os.getenv("REALITY_SHORT_ID", ""),
        reality_sni=os.getenv("REALITY_SNI", "www.microsoft.com"),
        reality_fingerprint=os.getenv("REALITY_FINGERPRINT", "chrome"),
        xray_config_path=Path(os.getenv("XRAY_CONFIG_PATH", "/etc/xray/config.json")),
        database_path=Path(os.getenv("DATABASE_PATH", "/data/vpn.db")),
        max_users=int(os.getenv("MAX_USERS", "50")),
        default_traffic_gb=int(os.getenv("DEFAULT_TRAFFIC_GB", "100")),
    )
