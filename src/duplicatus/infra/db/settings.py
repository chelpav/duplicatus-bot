"""Настройки подключения к Postgres (pydantic-settings).

Чувствительные значения дефолтов не имеют: без переменных окружения
приложение не собирается. Имена переменных совпадают с db-сервисом
docker compose (POSTGRES_HOST, POSTGRES_PORT, ...).
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class DbSettings(BaseSettings):
    """Подключение к Postgres; MIGRATIONS_SCHEMA — обычная настройка с дефолтом."""

    model_config = SettingsConfigDict(env_prefix='POSTGRES_')

    HOST: str
    PORT: int
    DB: str
    USER: str
    PASSWORD: str
    MIGRATIONS_SCHEMA: str = 'classic_migrations'

    @property
    def CONN_INFO(self) -> str:
        """Строка подключения psycopg."""
        return (
            f'postgresql://{self.USER}:{self.PASSWORD}'
            f'@{self.HOST}:{self.PORT}/{self.DB}'
        )
