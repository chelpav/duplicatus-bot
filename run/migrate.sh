#!/bin/sh
# Применить миграции к БД из .env (локально и на VPS одинаково).
set -eu
cd "$(dirname "$0")/.."
docker compose --profile migrate run --rm migrate
