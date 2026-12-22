#!/bin/sh
# Бэкап БД в backups/<дата>.dump (pg_dump -Fc внутри контейнера db).
# Пример cron на VPS:  30 3 * * *  /opt/duplicatus/run/backup-db.sh
set -eu
cd "$(dirname "$0")/.."
# .env разбираем построчно, а не «. ./.env»: в значениях есть пробелы
# (cron-расписания), которые POSIX-shell исполняет как команду.
DB_USER="$(sed -n 's/^POSTGRES_USER=//p' .env 2>/dev/null | tail -1)"
DB_USER="${DB_USER:-duplicatus}"
DB_NAME="$(sed -n 's/^POSTGRES_DB=//p' .env 2>/dev/null | tail -1)"
DB_NAME="${DB_NAME:-duplicatus}"
mkdir -p backups
STAMP=$(date +%Y%m%d-%H%M%S)
docker compose exec -T db pg_dump -U "$DB_USER" -d "$DB_NAME" -Fc \
    > "backups/duplicatus-${STAMP}.dump"
echo "Бэкап: backups/duplicatus-${STAMP}.dump"
