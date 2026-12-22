#!/bin/sh
# Обновить код с GitHub и перезапустить сервисы с новым кодом (одной командой).
# Локальные правки файлов репозитория отбрасываются; .env и volumes/ не трогаются.
# Использование: sh run/update.sh [ветка]   (по умолчанию main)
set -eu
cd "$(dirname "$0")/.."

# Блокировка от параллельных запусков (автодеплой из Actions + вручную).
# На macOS flock нет — пропускаем, там параллельность не грозит.
if command -v flock >/dev/null 2>&1; then
  exec 9>/tmp/duplicatus-update.lock
  flock -n 9 || { echo "update.sh уже выполняется — пропускаю"; exit 0; }
fi

branch="${1:-main}"
git fetch origin
git reset --hard "origin/$branch"
sh run/run-longpolling.sh
# убрать слои от прошлых сборок (диск VPS маленький)
docker image prune -f >/dev/null
