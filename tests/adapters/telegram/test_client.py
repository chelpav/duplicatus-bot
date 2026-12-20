"""Тесты клиента Bot API против локальной HTTP-заглушке."""

import json
import logging
import threading
from collections.abc import Iterator
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import cast

import pydantic
import pytest

from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.integrations.telegram.client import (
    TelegramClient,
    TelegramResponseInvalid,
    TelegramUnavailable,
    utf16_span,
)
from duplicatus.integrations.telegram.settings import TelegramSettings
from duplicatus.integrations.telegram.stickers import STICKERS

CHAT_ID = -1001323526082


@dataclass
class StubRequest:
    method: str
    payload: dict[str, object] | None
    body: bytes


class _StubState:
    def __init__(self) -> None:
        self.requests: list[StubRequest] = []
        self.responses: dict[str, object] = {}
        self.raw_responses: dict[str, bytes] = {}
        self.status: int = 200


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
            state.requests.append(
                StubRequest(method=method, payload=payload, body=body)
            )
            if method in state.raw_responses:
                data = state.raw_responses[method]
            else:
                result = state.responses.get(method, [])
                data = json.dumps({'ok': True, 'result': result}).encode()
            self.send_response(state.status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args: object) -> None:
            pass

    return Handler


class TelegramStub:
    """HTTP-заглушка Bot API: помнит запросы, отвечает заготовками."""

    def __init__(self, state: _StubState, server: ThreadingHTTPServer) -> None:
        self._state = state
        self._server = server

    @property
    def url(self) -> str:
        host, port = self._server.server_address[:2]
        assert isinstance(port, int)
        return f'http://{host}:{port}'

    @property
    def requests(self) -> list[StubRequest]:
        return self._state.requests

    def respond(self, method: str, result: object) -> None:
        self._state.responses[method] = result

    def respond_raw(self, method: str, data: bytes) -> None:
        self._state.raw_responses[method] = data

    def fail_with(self, status: int) -> None:
        self._state.status = status


@pytest.fixture
def telegram_stub() -> Iterator[TelegramStub]:
    state = _StubState()
    server = ThreadingHTTPServer(('127.0.0.1', 0), _handler(state))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield TelegramStub(state=state, server=server)
    server.shutdown()
    thread.join(timeout=5)


@pytest.fixture
def telegram_client(
    telegram_stub: TelegramStub, logger: logging.Logger
) -> TelegramClient:
    settings = TelegramSettings(BOT_TOKEN='stub-token', API_URL=telegram_stub.url)
    return TelegramClient(settings=settings, logger=logger)


def _update_payload(text: str, entities: list[dict[str, object]]) -> dict[str, object]:
    return {
        'update_id': 7,
        'message': {
            'message_id': 1,
            'date': 1760000000,
            'chat': {'id': CHAT_ID},
            'text': text,
            'entities': entities,
        },
    }


def test_send_message_posts_json(
    telegram_stub: TelegramStub, telegram_client: TelegramClient
) -> None:
    telegram_client.send_message(CHAT_ID, 'привет')
    [request] = telegram_stub.requests
    assert request.method == 'sendMessage'
    assert request.payload == {
        'chat_id': CHAT_ID,
        'text': 'привет',
        'parse_mode': 'HTML',
    }


def test_send_sticker_posts_json(
    telegram_stub: TelegramStub, telegram_client: TelegramClient
) -> None:
    telegram_client.send_sticker(CHAT_ID, 'CAACAgIA')
    [request] = telegram_stub.requests
    assert request.method == 'sendSticker'
    assert request.payload == {'chat_id': CHAT_ID, 'sticker': 'CAACAgIA'}


def test_send_document_posts_multipart(
    telegram_stub: TelegramStub, telegram_client: TelegramClient
) -> None:
    telegram_client.send_document(CHAT_ID, 'report.xlsx', b'data')
    [request] = telegram_stub.requests
    assert request.method == 'sendDocument'
    assert b'report.xlsx' in request.body
    assert b'chat_id' in request.body


def test_send_answer_plain_posts_only_message(
    telegram_stub: TelegramStub, telegram_client: TelegramClient
) -> None:
    """plain — без стикера: ежедневное сообщение не разбавляется картинкой."""
    telegram_client.send_answer(
        CHAT_ID, TextAnswer(text='обестоки', flavor=AnswerFlavor.plain)
    )
    [request] = telegram_stub.requests
    assert request.method == 'sendMessage'
    assert request.payload == {
        'chat_id': CHAT_ID,
        'text': 'обестоки',
        'parse_mode': 'HTML',
    }


def test_send_answer_greetings_posts_sticker_and_message(
    telegram_stub: TelegramStub, telegram_client: TelegramClient
) -> None:
    telegram_client.send_answer(
        CHAT_ID, TextAnswer(text='приветствие', flavor=AnswerFlavor.greetings)
    )
    assert [request.method for request in telegram_stub.requests] == [
        'sendSticker',
        'sendMessage',
    ]
    assert telegram_stub.requests[0].payload == {
        'chat_id': CHAT_ID,
        'sticker': STICKERS[AnswerFlavor.greetings],
    }


def test_send_answer_file_posts_sticker_message_document(
    telegram_stub: TelegramStub, telegram_client: TelegramClient
) -> None:
    telegram_client.send_answer(
        CHAT_ID,
        FileAnswer(
            text='отчёт',
            flavor=AnswerFlavor.heart,
            file_name='stats.xlsx',
            content=b'data',
        ),
    )
    assert [request.method for request in telegram_stub.requests] == [
        'sendSticker',
        'sendMessage',
        'sendDocument',
    ]
    assert b'stats.xlsx' in telegram_stub.requests[2].body


def test_get_updates_parses_contract(
    telegram_stub: TelegramStub, telegram_client: TelegramClient
) -> None:
    telegram_stub.respond(
        'getUpdates',
        [_update_payload('#ересь 1', [{'type': 'hashtag', 'offset': 0, 'length': 6}])],
    )
    [update] = telegram_client.get_updates(offset=0, timeout=0)
    assert update.update_id == 7
    assert update.message is not None
    assert update.message.chat.id == CHAT_ID
    assert update.message.text == '#ересь 1'


def test_parse_update_validates_contract(telegram_client: TelegramClient) -> None:
    update = telegram_client.parse_update(_update_payload('текст', []))
    assert update.update_id == 7
    with pytest.raises(pydantic.ValidationError):
        telegram_client.parse_update({'update_id': 'не число'})


def test_api_failure_raises_unavailable(
    telegram_stub: TelegramStub, telegram_client: TelegramClient
) -> None:
    telegram_stub.fail_with(500)
    with pytest.raises(TelegramUnavailable):
        telegram_client.get_updates(offset=0, timeout=0)


def test_invalid_json_raises_response_invalid(
    telegram_stub: TelegramStub, telegram_client: TelegramClient
) -> None:
    telegram_stub.respond_raw('getUpdates', b'not json')
    with pytest.raises(TelegramResponseInvalid):
        telegram_client.get_updates(offset=0, timeout=0)


def test_ok_false_raises_response_invalid(
    telegram_stub: TelegramStub, telegram_client: TelegramClient
) -> None:
    telegram_stub.respond_raw('getUpdates', b'{"ok": false}')
    with pytest.raises(TelegramResponseInvalid):
        telegram_client.get_updates(offset=0, timeout=0)


def test_delete_webhook_posts(
    telegram_stub: TelegramStub, telegram_client: TelegramClient
) -> None:
    telegram_client.delete_webhook()
    [request] = telegram_stub.requests
    assert request.method == 'deleteWebhook'


def test_utf16_span_with_emoji() -> None:
    text = '😀 #ересь тайник'
    start, end = utf16_span(text, 3, 6)
    assert text[start:end] == '#ересь'


def test_utf16_span_without_emoji() -> None:
    text = '#испорчен 9854'
    start, end = utf16_span(text, 0, 9)
    assert text[start:end] == '#испорчен'


def test_utf16_span_beyond_text_is_empty() -> None:
    start, end = utf16_span('#ересь', 100, 5)
    assert start == end == len('#ересь')
