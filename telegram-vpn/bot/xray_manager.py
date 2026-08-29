import json
import subprocess
from pathlib import Path
from urllib.parse import quote

from config import Settings


class XrayManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.config_path = settings.xray_config_path

    def _load_config(self) -> dict:
        with self.config_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _save_config(self, config: dict) -> None:
        with self.config_path.open("w", encoding="utf-8") as file:
            json.dump(config, file, indent=2, ensure_ascii=False)
            file.write("\n")

    def sync_clients(self, uuids: list[str]) -> None:
        config = self._load_config()
        inbound = config["inbounds"][0]
        inbound["settings"]["clients"] = [
            {"id": user_uuid, "flow": "xtls-rprx-vision"}
            for user_uuid in uuids
        ]

        reality = inbound["streamSettings"]["realitySettings"]
        reality["privateKey"] = self.settings.reality_private_key
        reality["serverNames"] = [self.settings.reality_sni]
        reality["shortIds"] = [self.settings.reality_short_id]
        reality["dest"] = f"{self.settings.reality_sni}:443"

        inbound["port"] = self.settings.server_port
        self._save_config(config)
        self._reload_xray()

    def _reload_xray(self) -> None:
        try:
            subprocess.run(
                ["docker", "restart", "vpn-xray"],
                check=True,
                capture_output=True,
                text=True,
            )
        except (subprocess.CalledProcessError, FileNotFoundError):
            # На хосте без Docker можно перезапустить systemd-сервис вручную.
            pass

    def build_vless_link(self, user_uuid: str, label: str) -> str:
        params = {
            "type": "tcp",
            "security": "reality",
            "pbk": self.settings.reality_public_key,
            "fp": self.settings.reality_fingerprint,
            "sni": self.settings.reality_sni,
            "sid": self.settings.reality_short_id,
            "flow": "xtls-rprx-vision",
        }
        query = "&".join(f"{key}={quote(value)}" for key, value in params.items())
        return (
            f"vless://{user_uuid}@{self.settings.server_ip}:"
            f"{self.settings.server_port}?{query}#{quote(label)}"
        )

    def build_subscription_text(self, user_uuid: str, label: str) -> str:
        return self.build_vless_link(user_uuid, label)
