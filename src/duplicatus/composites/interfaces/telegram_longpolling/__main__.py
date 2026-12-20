"""Режим long polling: цикл getUpdates (запуск только как модуль)."""

import logging
import time

from duplicatus.composites.integrations.telegram.client import client
from duplicatus.composites.integrations.telegram.settings import settings

# Импорт модуля подписчика регистрирует реакцию на HeresyRepeated (паттерн композита)
from duplicatus.composites.integrations.telegram.subscribers import (  # noqa: F401
    warn_heresy,  # pyright: ignore[reportUnusedImport]  # импорт ради побочного эффекта регистрации
)
from duplicatus.composites.integrations.telegram.use_cases.handle_update import (
    handle_update,
)
from duplicatus.integrations.telegram.client import TelegramUnavailable

RECONNECT_PAUSE_SECONDS = 5


def run_polling() -> None:
    """Цикл апдейтов: смещение сдвигается за каждый обработанный апдейт."""
    logging.basicConfig(level=logging.INFO)
    client.delete_webhook()
    logger = logging.getLogger(__name__)
    logger.info('Long polling запущен: таймаут %d с', settings.POLL_TIMEOUT)
    offset = 0
    while True:
        try:
            updates = client.get_updates(offset=offset, timeout=settings.POLL_TIMEOUT)
        except TelegramUnavailable as ex:
            logger.warning(
                'getUpdates не удался (%s), пауза %d с',
                ex,
                RECONNECT_PAUSE_SECONDS,
            )
            time.sleep(RECONNECT_PAUSE_SECONDS)
            continue
        for update in updates:
            offset = update.update_id + 1
            try:
                handle_update.run(update)
            except Exception:
                logger.exception('Апдейт %d не обработан', update.update_id)


if __name__ == '__main__':
    run_polling()
