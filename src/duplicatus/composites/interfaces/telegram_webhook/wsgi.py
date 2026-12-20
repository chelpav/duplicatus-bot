"""Вебхук-приложение композита: инстансы подставлены, подписчик зарегистрирован."""

# Импорт модуля подписчика регистрирует реакцию на HeresyRepeated (паттерн композита)
from duplicatus.composites.integrations.telegram.subscribers import (  # noqa: F401
    warn_heresy,  # pyright: ignore[reportUnusedImport]  # импорт ради побочного эффекта регистрации
)
from duplicatus.composites.interfaces.telegram_webhook.resources.updates import (
    updates_resource,
)
from duplicatus.interfaces.telegram_webhook.app import create_app

app = create_app(updates=updates_resource)
