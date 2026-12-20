"""Запуск вебхука через waitress (вызывается только как модуль)."""

import logging

from waitress import serve

from duplicatus.composites.interfaces.telegram_webhook.settings import settings
from duplicatus.composites.interfaces.telegram_webhook.wsgi import app


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    serve(app, host=settings.LISTEN_HOST, port=settings.LISTEN_PORT)


if __name__ == '__main__':
    main()
