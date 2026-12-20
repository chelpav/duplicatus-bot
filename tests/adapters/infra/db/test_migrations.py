"""Тесты миграций: наличие откатов и полный цикл применить-откатить-применить."""

from classic.migrations import MigrationsCollection, Migrator

from duplicatus.infra.db.constants import MIGRATIONS_DIR_PATH
from duplicatus.infra.db.settings import DbSettings

_HOOKS = {'pre-apply.sql', 'post-apply.sql', 'pre-rollback.sql', 'post-rollback.sql'}


def test_every_migration_has_rollback_file() -> None:
    migrations = [
        path
        for path in MIGRATIONS_DIR_PATH.glob('*.sql')
        if not path.name.endswith('.rollback.sql') and path.name not in _HOOKS
    ]
    assert migrations, 'каталог миграций пуст'
    for path in migrations:
        rollback = path.with_name(path.name[:-4] + '.rollback.sql')
        assert rollback.exists(), f'нет отката для {path.name}'


def test_rollback_then_apply_cycle(migrated_db: None, db_settings: DbSettings) -> None:
    """Полный цикл на истории сессии: состояние после теста восстанавливается."""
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
        hooks, migrations = collection.to_rollback(migrator.history())
        migrator.rollback(migrations, hooks)
        hooks, migrations = collection.to_apply(migrator.history())
        migrator.apply(migrations, hooks)
