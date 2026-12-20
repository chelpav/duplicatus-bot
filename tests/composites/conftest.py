"""E2E окружение композита: настоящая БД, HTTP-заглушка Bot API, настоящий композит.

Заглушка Bot API объявлена в conftest, а не в файлах тестов: она нужна сразу
двум файлам, а сессионные фейки живут в conftest (скилл composite).
"""

import json
import threading
from collections.abc import Iterator
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import cast

import pytest
from falcon import testing

from duplicatus.app.commands.daily.send_daily_annulation import SendDailyAnnulation
from duplicatus.app.commands.daily.send_everyday_message import SendEverydayMessage
from duplicatus.integrations.telegram.client import TelegramClient

SECRET = 'e2e-secret'


@dataclass(frozen=True)
class StubCall:
    """Один запрос бота к Bot API: метод, распарсенный JSON и сырое тело."""

    method: str
    payload: dict[str, object] | None
    body: bytes


class _StubState:
    """Обычный класс: у датакласса поля-состояние давали ложные срабатывания vulture."""

    def __init__(self) -> None:
        self.calls: list[StubCall] = []
        self.status = 200


def _handler(state: _StubState) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            assert self.rfile is not None
            assert self.wfile is not None
            length = int(self.headers.get('Content-Length') or 0)
            body = self.rfile.read(length)
            method = self.path.rsplit('/', 1)[-1]
            payload: dict[str, object] | None = None
            if 'json' in (self.headers.get('Content-Type') or ''):
                decoded: object = json.loads(body)
                if isinstance(decoded, dict):
                    payload = cast('dict[str, object]', decoded)
            state.calls.append(StubCall(method=method, payload=payload, body=body))
            data = json.dumps({'ok': True, 'result': []}).encode()
            self.send_response(state.status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args: object) -> None:
            pass

    return Handler


class TelegramStub:
    """HTTP-заглушка Bot API: помнит всё отправленное собранным ботом."""

    def __init__(self, state: _StubState, server: ThreadingHTTPServer) -> None:
        self._state = state
        self._server = server

    @property
    def url(self) -> str:
        host, port = self._server.server_address[:2]
        assert isinstance(port, int)
        return f'http://{host}:{port}'

    @property
    def calls(self) -> list[StubCall]:
        return self._state.calls

    def fail_with(self, status: int) -> None:
        self._state.status = status

    def restore(self) -> None:
        """Заглушка живёт всю сессию: возврат успеха после запланированного сбоя."""
        self._state.status = 200


@pytest.fixture(scope='session')
def telegram_stub() -> Iterator[TelegramStub]:
    state = _StubState()
    server = ThreadingHTTPServer(('127.0.0.1', 0), _handler(state))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield TelegramStub(state=state, server=server)
    server.shutdown()
    thread.join(timeout=5)


@pytest.fixture(scope='session')
def test_env(migrated_db: None, telegram_stub: TelegramStub) -> Iterator[None]:
    """Композит создаёт инстансы при импорте: окружение до первого импорта.

    БД та же, против которой запущен прогон (окружение запуска не меняется);
    Bot API заменён заглушкой, секрет вебхука фиксирован.
    """
    with pytest.MonkeyPatch.context() as env:
        env.setenv('TELEGRAM_BOT_TOKEN', 'e2e-token')
        env.setenv('TELEGRAM_API_URL', telegram_stub.url)
        env.setenv('WEBHOOK_LISTEN_HOST', '127.0.0.1')
        env.setenv('WEBHOOK_LISTEN_PORT', '8080')
        env.setenv('WEBHOOK_SECRET', SECRET)
        env.setenv('BOT_CHAT_ID', '-1001323526082')
        yield


@pytest.fixture(scope='session')
def webhook(test_env: None) -> testing.TestClient:
    """Собранный wsgi-композит: подписчик предупреждений уже зарегистрирован."""
    from duplicatus.composites.interfaces.telegram_webhook.wsgi import app

    return testing.TestClient(app)


@pytest.fixture(scope='session')
def telegram_bot(test_env: None) -> TelegramClient:
    """Клиент композита: повторы чтений навешаны в композите, их и проверяем."""
    from duplicatus.composites.integrations.telegram.client import client

    return client


@pytest.fixture(scope='session')
def send_daily_annulation(test_env: None) -> SendDailyAnnulation:
    from duplicatus.composites.app.commands.daily.send_daily_annulation import (
        send_daily_annulation,
    )

    return send_daily_annulation


@pytest.fixture(scope='session')
def send_everyday_message(test_env: None) -> SendEverydayMessage:
    from duplicatus.composites.app.commands.daily.send_everyday_message import (
        send_everyday_message,
    )

    return send_everyday_message
