"""Ресурс приёма апдейтов Telegram (вебхук)."""

from typing import Protocol

import falcon

_SECRET_HEADER = 'X-Telegram-Bot-Api-Secret-Token'


class UpdateHandler(Protocol):
    """Оркестратор апдейта: вебхуку важен только метод run.

    Протокол здесь, а не класс из integrations: слои-адаптеры не импортируют
    друг друга, композит подставляет оркестратор Telegram при сборке.
    """

    def run(self, payload: object) -> None: ...


class UpdatesResource:
    """POST вебхука: сырой JSON уходит в оркестратор как есть."""

    def __init__(self, handle_update: UpdateHandler, secret: str = '') -> None:
        self._handle_update = handle_update
        self._secret = secret

    def on_post(self, req: falcon.Request, resp: falcon.Response) -> None:
        if self._secret and req.get_header(_SECRET_HEADER) != self._secret:
            raise falcon.HTTPForbidden(title='неверный секрет вебхука')
        self._handle_update.run(req.media)  # pyright: ignore[reportAny]
