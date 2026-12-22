#!/bin/sh
# Обновить код с GitHub и перезапустить сервисы с новым кодом (одной командой).
# Локальные правки файлов репозитория отбрасываются; .env и volumes/ не трогаются.
# Использование: sh run/update.sh [ветка]   (по умолчанию main)
set -eu
cd "$(dirname "$0")/.."
branch="${1:-main}"
git fetch origin
git reset --hard "origin/$branch"
sh run/run-longpolling.sh
# убрать слои от прошлых сборок (диск VPS маленький)
docker image prune -f >/dev/null
