"""Сборка falcon-приложения вебхука (без инстансов: их подставляет композит)."""

import falcon
import orjson
import pydantic
from falcon.media import JSONHandler

from duplicatus.app.domain.errors import DomainError
from duplicatus.app.errors import AppError
from duplicatus.interfaces.telegram_webhook.errors import (
    serialize_app_error,
    serialize_validation_error,
)
from duplicatus.interfaces.telegram_webhook.resources.updates import UpdatesResource


def create_app(updates: UpdatesResource) -> falcon.App:
    """Вебхук: один маршрут, orjson, обработчики ошибок."""
    app = falcon.App()
    orjson_handler = JSONHandler(dumps=orjson.dumps, loads=orjson.loads)
    app.req_options.media_handlers[falcon.MEDIA_JSON] = orjson_handler
    app.resp_options.media_handlers[falcon.MEDIA_JSON] = orjson_handler
    app.add_error_handler(pydantic.ValidationError, serialize_validation_error)
    # По одному классу: перегрузки falcon печатают класс в тип хендлера
    app.add_error_handler(AppError, serialize_app_error)
    app.add_error_handler(DomainError, serialize_app_error)
    app.add_route('/updates', updates)
    return app
