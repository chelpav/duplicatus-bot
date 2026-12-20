"""Обработчики ошибок вебхука: единая точка перевода ошибок в HTTP."""

from dataclasses import dataclass
from typing import Any

import falcon
import orjson
import pydantic

from duplicatus.app.domain.errors import DomainError
from duplicatus.app.errors import AppError


@dataclass(frozen=True)
class ErrorDetail:
    """Контракт тела ответа с ошибкой."""

    type: str
    msg: str
    ctx: dict[str, Any]


def serialize_validation_error(
    req: falcon.Request,
    resp: falcon.Response,
    error: pydantic.ValidationError,
    params: object,
) -> None:
    """Невалидный ввод (аспект валидации / контракт апдейта) — 400."""
    del req, params
    resp.status = falcon.HTTP_400
    resp.content_type = falcon.MEDIA_JSON
    resp.data = orjson.dumps(
        [ErrorDetail(type='ValidationError', msg=str(error), ctx={})]
    )


def serialize_app_error(
    req: falcon.Request,
    resp: falcon.Response,
    error: AppError | DomainError,
    params: object,
) -> None:
    """Ожидаемая ошибка приложения или домена — 422 с её именем и полями."""
    del req, params
    resp.status = falcon.HTTP_422
    resp.content_type = falcon.MEDIA_JSON
    resp.data = orjson.dumps(
        [ErrorDetail(type=type(error).__name__, msg=str(error), ctx=vars(error))]
    )
