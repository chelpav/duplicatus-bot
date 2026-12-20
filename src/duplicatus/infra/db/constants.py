"""Пути к каталогам SQL адаптера БД и общий тип движка."""

from pathlib import Path
from typing import Any

from classic.db_tools import Engine

SQL_DIR_PATH = Path(__file__).parent / 'sql'
MIGRATIONS_DIR_PATH = SQL_DIR_PATH / 'migrations'

# Тип движка classic-db-tools для psycopg. Строки драйвера никогда не читаются
# напрямую (маппинг map_to/scalar), поэтому тип строки — Any.
type DbEngine = Engine[tuple[Any, ...]]
