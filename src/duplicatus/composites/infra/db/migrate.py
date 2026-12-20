"""Точка входа применения миграций (one-shot сервис migrate в docker compose)."""

import logging

from classic.migrations import MigrationsCollection, Migrator

from duplicatus.composites.infra.db.settings import settings
from duplicatus.infra.db.constants import MIGRATIONS_DIR_PATH

logger = logging.getLogger(__name__)


def apply() -> None:
    """Применяет все неприменённые миграции к БД из окружения."""
    collection = MigrationsCollection(sources=[MIGRATIONS_DIR_PATH])
    with Migrator(
        driver='psycopg',
        db_host=settings.HOST,
        db_port=settings.PORT,
        db_name=settings.DB,
        db_user=settings.USER,
        db_pass=settings.PASSWORD,
        migration_schema=settings.MIGRATIONS_SCHEMA,
    ) as migrator:
        hooks, migrations = collection.to_apply(migrator.history())
        logger.info('Миграции к применению: %s', [m.id for m in migrations])
        migrator.apply(migrations, hooks)
        logger.info('Миграции применены')


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    apply()
