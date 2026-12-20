#!/bin/sh
# Бэкап БД в backups/<дата>.dump (pg_dump -Fc внутри контейнера db).
# Пример cron на VPS:  30 3 * * *  /opt/duplicatus/run/backup-db.sh
set -eu
cd "$(dirname "$0")/.."
if [ -f .env ]; then set -a; . ./.env; set +a; fi
DB_USER="${POSTGRES_USER:-duplicatus}"
DB_NAME="${POSTGRES_DB:-duplicatus}"
mkdir -p backups
STAMP=$(date +%Y%m%d-%H%M%S)
docker compose exec -T db pg_dump -U "$DB_USER" -d "$DB_NAME" -Fc \
    > "backups/duplicatus-${STAMP}.dump"
echo "Бэкап: backups/duplicatus-${STAMP}.dump"
