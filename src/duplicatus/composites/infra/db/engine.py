"""Инстанс Engine адаптера БД: тот же вызов используется тестами адаптера."""

import psycopg
from classic.db_tools import Engine

from duplicatus.composites.infra.db.settings import settings
from duplicatus.infra.db.constants import SQL_DIR_PATH, DbEngine

# Аннотация DbEngine важна: без неё Engine[Unknown] расползается по всем
# инстансам гейтвеев композита.
engine: DbEngine = Engine(  # pyright: ignore[reportCallIssue, reportUnknownVariableType]  # перегруженный cursor psycopg не выводится в протокол classic-db-tools; работоспособность проверяют тесты адаптера
    psycopg,
    lambda: psycopg.connect(conninfo=settings.CONN_INFO),  # pyright: ignore[reportArgumentType]  # курсор psycopg не выводится в протокол classic-db-tools
    templates_dirs=[SQL_DIR_PATH],
)
