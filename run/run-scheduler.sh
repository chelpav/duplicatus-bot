#!/bin/sh
# Запустить только планировщик фоновых задач (к уже работающему боту).
set -eu
cd "$(dirname "$0")/.."
docker compose --profile scheduler up -d --build
docker compose ps scheduler
