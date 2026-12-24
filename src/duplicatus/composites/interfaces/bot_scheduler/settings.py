"""Настройки процесса планировщика (pydantic-settings)."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class BotSchedulerSettings(BaseSettings):
    """CHAT_ID обязателен; расписания и таймзона — обычные настройки с дефолтами."""

    model_config = SettingsConfigDict(env_prefix='BOT_')

    CHAT_ID: int
    ANNULATION_CRON: str = '0 16 * * *'
    EVERYDAY_CRON: str = '0 13 * * *'
    TZ: str = 'Europe/Moscow'


settings = BotSchedulerSettings()  # pyright: ignore[reportCallIssue]  # CHAT_ID приходит из окружения запуска; pyright-плагина pydantic нет
