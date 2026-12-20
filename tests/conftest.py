"""Общие фикстуры всех тестов: in-memory репозиторий и тестовая БД.

In-memory репозиторий участвует в контрактных тестах репозитория БД, поэтому
объявлен в корневом conftest. Фикстуры БД общие для тестов адаптера и композита.
"""

from collections.abc import Iterator
from copy import deepcopy

import psycopg
import pytest
from classic.criteria import Criteria
from classic.db_tools import Engine
from classic.migrations import MigrationsCollection, Migrator
from psycopg import sql

from duplicatus.app.domain.message import Message, MessagesRepo
from duplicatus.infra.db.constants import MIGRATIONS_DIR_PATH, SQL_DIR_PATH, DbEngine
from duplicatus.infra.db.settings import DbSettings


class InMemoryMessagesRepo(MessagesRepo):
    """Ведёт себя как боевая реализация: идемпотентный upsert по (chat, message_id)."""

    def __init__(self) -> None:
        self._messages: dict[tuple[int, int], Message] = {}
        self._next_inner_id = 1

    def save(self, message: Message) -> Message:
        message.check()
        key = (message.chat_id, message.message_id)
        stored = self._messages.get(key)
        if stored is not None:
            message.inner_id = stored.inner_id
        elif message.inner_id is None:
            message.inner_id = self._next_inner_id
            self._next_inner_id += 1
        self._messages[key] = deepcopy(message)
        return message

    def find(self, criteria: Criteria[Message]) -> list[Message]:
        return [
            deepcopy(message)
            for message in self._messages.values()
            if criteria.is_satisfied_by(message)
        ]


@pytest.fixture
def messages_repo() -> InMemoryMessagesRepo:
    return InMemoryMessagesRepo()


@pytest.fixture(scope='session')
def db_settings() -> DbSettings:
    """Значения приходят из тестового окружения: те же имена переменных, что и в бою."""
    return DbSettings()  # pyright: ignore[reportCallIssue]  # BaseSettings берёт значения из окружения; pyright-плагина pydantic нет


@pytest.fixture(scope='session')
def migrated_db(db_settings: DbSettings) -> Iterator[None]:
    """Применяет миграции один раз на прогон; teardown дропает схемы целиком."""
    collection = MigrationsCollection(sources=[MIGRATIONS_DIR_PATH])
    with Migrator(
        driver='psycopg',
        db_host=db_settings.HOST,
        db_port=db_settings.PORT,
        db_name=db_settings.DB,
        db_user=db_settings.USER,
        db_pass=db_settings.PASSWORD,
        migration_schema=db_settings.MIGRATIONS_SCHEMA,
    ) as migrator:
        hooks, migrations = collection.to_apply(migrator.history())
        migrator.apply(migrations, hooks)
    yield
    with psycopg.connect(db_settings.CONN_INFO, autocommit=True) as conn:
        conn.cursor().execute(sql.SQL('DROP SCHEMA IF EXISTS duplicatus CASCADE'))
        conn.cursor().execute(
            sql.SQL('DROP SCHEMA IF EXISTS {} CASCADE').format(
                sql.Identifier(db_settings.MIGRATIONS_SCHEMA)
            )
        )


@pytest.fixture(scope='session')
def db_engine(migrated_db: None, db_settings: DbSettings) -> Iterator[DbEngine]:
    """Тот же вызов Engine, что и в композите, - тесты проверяют боевой движок."""
    engine = Engine(  # pyright: ignore[reportCallIssue, reportUnknownVariableType]  # перегруженный cursor psycopg не выводится в протокол classic-db-tools; работоспособность проверяют тесты адаптера
        psycopg,
        lambda: psycopg.connect(conninfo=db_settings.CONN_INFO),  # pyright: ignore[reportArgumentType]  # курсор psycopg не выводится в протокол classic-db-tools
        templates_dirs=[SQL_DIR_PATH],
    )
    yield engine
    engine.close()


@pytest.fixture(scope='session')
def raw_db(db_engine: DbEngine) -> DbEngine:
    """Прямые SQL-проверки и очистка состояния (scalar/scalars/execute движка)."""
    return db_engine
