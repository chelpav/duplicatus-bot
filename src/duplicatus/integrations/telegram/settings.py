"""Настройки интеграции с Telegram (pydantic-settings).

BOT_TOKEN чувствителен и дефолта не имеет: без переменной окружения
приложение не собирается. Остальные — обычные настройки с безопасными
дефолтами.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class TelegramSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix='TELEGRAM_')

    BOT_TOKEN: str
    API_URL: str = 'https://api.telegram.org'
    TZ: str = 'Europe/Moscow'
    POLL_TIMEOUT: int = 25
