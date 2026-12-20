#!/bin/sh
# Запустить бота в режиме long polling (+ планировщик ежедневных задач).
# Вебхук и long polling взаимоисключающи на одном токене.
set -eu
cd "$(dirname "$0")/.."
docker compose --profile polling --profile scheduler up -d --build
docker compose ps
