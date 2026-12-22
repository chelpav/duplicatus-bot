#!/bin/sh
# Восстановить БД из дампа: run/restore-db.sh backups/duplicatus-XXXX.dump
# База пересоздаётся: данные текущей БД будут заменены содержимым дампа.
set -eu
cd "$(dirname "$0")/.."
if [ "$#" -ne 1 ]; then
    echo "использование: $0 <файл дампа>" >&2
    exit 2
fi
# .env разбираем построчно, а не «. ./.env»: в значениях есть пробелы
# (cron-расписания), которые POSIX-shell исполняет как команду.
DB_USER="$(sed -n 's/^POSTGRES_USER=//p' .env 2>/dev/null | tail -1)"
DB_USER="${DB_USER:-duplicatus}"
DB_NAME="$(sed -n 's/^POSTGRES_DB=//p' .env 2>/dev/null | tail -1)"
DB_NAME="${DB_NAME:-duplicatus}"
docker compose exec -T db dropdb -U "$DB_USER" --if-exists "$DB_NAME"
docker compose exec -T db createdb -U "$DB_USER" "$DB_NAME"
docker compose exec -T db pg_restore -U "$DB_USER" -d "$DB_NAME" --no-owner "$1"
echo "БД восстановлена из $1"
