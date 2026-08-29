#!/usr/bin/env bash
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Запустите от root: sudo bash scripts/install.sh"
  exit 1
fi

echo "=== Установка зависимостей ==="
apt-get update -qq
apt-get install -y -qq curl docker.io docker-compose-plugin python3 python3-pip openssl

systemctl enable --now docker

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"
bash scripts/setup.sh

echo ""
echo "=== Настройте .env и запустите ==="
echo "nano $PROJECT_DIR/.env"
echo "cd $PROJECT_DIR && docker compose up -d --build"
