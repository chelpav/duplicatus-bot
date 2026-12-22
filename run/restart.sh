#!/bin/sh
# Перезапустить сервисы без обновления кода и пересборки образа
# (например, после правки .env). После перезагрузки VPS сервисы поднимаются
# сами: Docker включён в автозагрузку, у контейнеров restart: unless-stopped.
set -eu
cd "$(dirname "$0")/.."
docker compose --profile polling --profile scheduler up -d
docker compose ps
