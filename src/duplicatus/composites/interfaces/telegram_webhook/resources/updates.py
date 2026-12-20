"""Инстанс ресурса апдейтов."""

from duplicatus.composites.integrations.telegram.use_cases.handle_update import (
    handle_update,
)
from duplicatus.composites.interfaces.telegram_webhook.settings import settings
from duplicatus.interfaces.telegram_webhook.resources.updates import UpdatesResource

updates_resource = UpdatesResource(handle_update=handle_update, secret=settings.SECRET)
