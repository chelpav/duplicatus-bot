"""Настройки приёма вебхука (pydantic-settings).

Хост и порт — часть адреса, задаются окружением без дефолтов. Секрет
необязателен: если задан, Telegram кладёт его в заголовок setWebhook.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class WebhookSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix='WEBHOOK_')

    LISTEN_HOST: str
    LISTEN_PORT: int
    SECRET: str = ''
