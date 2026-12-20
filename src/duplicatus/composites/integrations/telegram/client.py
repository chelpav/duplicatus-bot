"""Инстанс клиента Bot API; повторами обёрнуты только чтения."""

import logging

import tenacity

from duplicatus.composites.integrations.telegram.settings import settings
from duplicatus.integrations.telegram.client import (
    TelegramClient,
    TelegramUnavailable,
)

logger = logging.getLogger(__name__)

client = TelegramClient(settings=settings, logger=logger)

# Повторяются только чтения Bot API. send* неидемпотентны: повтор мог бы
# доставить сообщение дважды, поэтому остаются без повторов (скилл aspects-retrying).
client.get_updates = tenacity.retry(  # pyright: ignore[reportAttributeAccessIssue]  # аспект повтора навешивается в композите
    retry=tenacity.retry_if_exception_type(TelegramUnavailable),
    stop=tenacity.stop_after_attempt(3),
    wait=tenacity.wait_exponential(multiplier=1, max=10),
    reraise=True,
)(client.get_updates)
client.delete_webhook = tenacity.retry(  # pyright: ignore[reportAttributeAccessIssue]  # аспект повтора навешивается в композите
    retry=tenacity.retry_if_exception_type(TelegramUnavailable),
    stop=tenacity.stop_after_attempt(3),
    wait=tenacity.wait_exponential(multiplier=1, max=10),
    reraise=True,
)(client.delete_webhook)
