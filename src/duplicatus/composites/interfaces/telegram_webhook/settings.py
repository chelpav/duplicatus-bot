"""Инстанс настроек вебхука."""

from duplicatus.interfaces.telegram_webhook.settings import WebhookSettings

settings = WebhookSettings()  # pyright: ignore[reportCallIssue]  # LISTEN_HOST/PORT приходят из окружения запуска; pyright-плагина pydantic нет
