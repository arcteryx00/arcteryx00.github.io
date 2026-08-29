# Telegram VPN Bot (VLESS + Reality)

Собственный VPN-сервер с протоколом **VLESS + Reality** и Telegram-ботом для выдачи персональных ссылок.

## Что внутри

- **Xray-core** — VPN-сервер (VLESS, маскировка под HTTPS)
- **Telegram-бот** — регистрация, выдача ссылок, админ-панель
- **Docker Compose** — быстрый деплой на VPS

## Требования

- VPS с Ubuntu/Debian (рекомендуется за пределами РФ)
- Открытый порт **443/tcp**
- Docker и Docker Compose
- Telegram-бот (создать у [@BotFather](https://t.me/BotFather))

## Быстрый старт

### 1. Клонируйте и перейдите в папку

```bash
git clone <your-repo>
cd telegram-vpn
```

### 2. Установка (на VPS)

```bash
sudo bash scripts/install.sh
```

Скрипт сгенерирует ключи Reality и создаст файл `.env`.

### 3. Настройте `.env`

```bash
nano .env
```

| Параметр | Описание |
|----------|----------|
| `BOT_TOKEN` | Токен от @BotFather |
| `ADMIN_IDS` | Ваш Telegram ID (узнать у @userinfobot) |
| `SERVER_IP` | IP вашего VPS (заполняется автоматически) |

### 4. Запуск

```bash
docker compose up -d --build
```

### 5. Проверка

1. Откройте бота в Telegram
2. Нажмите `/start`
3. Получите ссылку через `/config`
4. Импортируйте в VPN-клиент

## Команды бота

### Для пользователей

| Команда | Описание |
|---------|----------|
| `/start` | Регистрация и приветствие |
| `/config` | Получить VLESS-ссылку |
| `/status` | Статус аккаунта |
| `/help` | Справка |

### Для администратора

| Команда | Описание |
|---------|----------|
| `/admin` | Список админ-команд |
| `/users` | Все пользователи |
| `/stats` | Статистика |
| `/disable <id>` | Отключить пользователя |
| `/enable <id>` | Включить пользователя |
| `/delete <id>` | Удалить пользователя |

## VPN-клиенты

| Платформа | Приложения |
|-----------|------------|
| Android | v2rayNG, NekoBox, Hiddify |
| iOS | Streisand, V2Box |
| Windows | v2rayN, Hiddify |
| macOS | V2Box, FoXray |
| Linux | Nekoray, Hiddify |

## Архитектура

```
Telegram Bot  ──►  SQLite (пользователи)
      │
      └──►  Xray config.json  ──►  Xray-core :443
                                        │
                                   VLESS + Reality
```

Каждый пользователь получает уникальный UUID. Бот синхронизирует список активных клиентов в конфиг Xray и перезапускает контейнер.

## Безопасность

- Используйте **Reality** — трафик выглядит как обычный HTTPS к `www.microsoft.com`
- Храните `.env` в секрете, не коммитьте в git
- Ограничьте `MAX_USERS` по необходимости
- Регулярно обновляйте Docker-образы: `docker compose pull && docker compose up -d`

## Ручная генерация ключей

```bash
docker run --rm teddysun/xray:latest xray x25519
openssl rand -hex 4   # short ID
```

## Устранение неполадок

**Бот не отвечает**
- Проверьте `BOT_TOKEN` в `.env`
- Логи: `docker compose logs -f bot`

**VPN не подключается**
- Убедитесь, что порт 443 открыт: `ufw allow 443/tcp`
- Проверьте `SERVER_IP` в `.env`
- Логи Xray: `docker compose logs -f xray`

**Перезапуск**
```bash
docker compose restart
```

## Лицензия

MIT
