#!/bin/sh
# Запустить бота в режиме вебхука (+ планировщик ежедневных задач).
# Нужен публичный HTTPS перед bot-webhook: caddy-профиль (deploy/Caddyfile)
# или внешний прокси. Вебхук регистрируется на Telegram вручную:
#   curl "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/setWebhook?url=https://<домен>/updates&secret_token=$WEBHOOK_SECRET"
set -eu
cd "$(dirname "$0")/.."
docker compose --profile webhook --profile scheduler up -d --build
docker compose ps
