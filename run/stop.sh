#!/bin/sh
# Остановить бота. Данные в volumes/ и бэкапы не трогаются.
set -eu
cd "$(dirname "$0")/.."
docker compose --profile polling --profile webhook --profile scheduler --profile webhook-tls down
