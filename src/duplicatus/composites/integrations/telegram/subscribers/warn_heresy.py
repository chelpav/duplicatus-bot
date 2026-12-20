"""Подписчик предупреждения о ереси: регистрируется созданием при импорте."""

import logging

from duplicatus.composites.app.hub import hub
from duplicatus.composites.integrations.telegram.client import client
from duplicatus.integrations.telegram.subscribers.warn_heresy import WarnHeresy

logger = logging.getLogger(__name__)

warn_heresy = WarnHeresy(hub=hub, messenger=client, logger=logger)
