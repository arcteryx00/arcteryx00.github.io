#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "=== Генерация ключей Reality ==="

if ! command -v docker &>/dev/null; then
  echo "Docker не найден. Установите Docker перед запуском."
  exit 1
fi

KEYS=$(docker run --rm teddysun/xray:latest xray x25519)
PRIVATE_KEY=$(echo "$KEYS" | awk -F': ' '/Private key|PrivateKey/ {print $2; exit}')
PUBLIC_KEY=$(echo "$KEYS" | awk -F': ' '/Public key|Password/ {print $2; exit}')
SHORT_ID=$(openssl rand -hex 4)
VLESS_UUID=$(cat /proc/sys/kernel/random/uuid 2>/dev/null || uuidgen)

SERVER_IP="${SERVER_IP:-}"
if [[ -z "$SERVER_IP" ]]; then
  SERVER_IP=$(curl -4 -s ifconfig.me || curl -4 -s icanhazip.com || echo "YOUR_SERVER_IP")
fi

echo ""
echo "Private Key: $PRIVATE_KEY"
echo "Public Key:  $PUBLIC_KEY"
echo "Short ID:    $SHORT_ID"
echo "UUID:        $VLESS_UUID"
echo "Server IP:   $SERVER_IP"
echo ""

ENV_FILE="$PROJECT_DIR/.env"
if [[ -f "$ENV_FILE" ]]; then
  cp "$ENV_FILE" "$ENV_FILE.bak"
fi

cat > "$ENV_FILE" <<EOF
BOT_TOKEN=PUT_YOUR_BOT_TOKEN_HERE
BOT_NAME=My VPN
BOT_USERNAME=your_bot
ADMIN_IDS=PUT_YOUR_TELEGRAM_ID

SERVER_IP=$SERVER_IP
SERVER_PORT=443
SUBSCRIPTION_PORT=8080
SUBSCRIPTION_BASE_URL=http://$SERVER_IP:8080

VLESS_UUID=$VLESS_UUID
REALITY_PUBLIC_KEY=$PUBLIC_KEY
REALITY_PRIVATE_KEY=$PRIVATE_KEY
REALITY_SHORT_ID=$SHORT_ID
REALITY_SNI=www.microsoft.com
REALITY_FINGERPRINT=chrome

XRAY_CONFIG_PATH=/etc/xray/config.json
DATABASE_PATH=/data/vpn.db

MAX_USERS=50
DEFAULT_TRAFFIC_GB=100
TRIAL_DAYS=3
REFERRAL_BONUS_DAYS=3
EOF

CONFIG_FILE="$PROJECT_DIR/xray/config.json"
python3 - <<PY
import json
from pathlib import Path

config_path = Path("$CONFIG_FILE")
config = json.loads(config_path.read_text())
inbound = config["inbounds"][0]
inbound["port"] = 443
inbound["settings"]["clients"] = [{"id": "$VLESS_UUID", "flow": "xtls-rprx-vision"}]
reality = inbound["streamSettings"]["realitySettings"]
reality["privateKey"] = "$PRIVATE_KEY"
reality["shortIds"] = ["$SHORT_ID"]
reality["serverNames"] = ["www.microsoft.com"]
reality["dest"] = "www.microsoft.com:443"
config_path.write_text(json.dumps(config, indent=2) + "\n")
PY

echo "=== Готово ==="
echo "1. Отредактируйте $ENV_FILE"
echo "   - BOT_TOKEN (от @BotFather)"
echo "   - ADMIN_IDS (ваш Telegram ID)"
echo "2. Запустите: cd $PROJECT_DIR && docker compose up -d"
echo "3. Откройте бота в Telegram и нажмите /start"
