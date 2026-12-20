"""Инстанс настроек Telegram: окружение валидируется при сборке композита."""

from duplicatus.integrations.telegram.settings import TelegramSettings

settings = TelegramSettings()  # pyright: ignore[reportCallIssue]  # BOT_TOKEN приходит из окружения запуска; pyright-плагина pydantic нет
