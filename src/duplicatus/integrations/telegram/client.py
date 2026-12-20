"""Клиент Telegram Bot API: контракт апдейтов, отправка ответов, long polling."""

import logging
from dataclasses import dataclass
from typing import Any, cast

import requests
from pydantic import TypeAdapter

from duplicatus.app.answers import FileAnswer, TextAnswer
from duplicatus.app.commands.messenger import Messenger
from duplicatus.integrations.telegram.settings import TelegramSettings
from duplicatus.integrations.telegram.stickers import STICKERS

# Запросы к Bot API синхронные: 30 секунд хватает и на getUpdates с таймаутом 25.
REQUEST_TIMEOUT_SECONDS = 30
# Успешный статус Bot API и граница BMP (символы выше занимают 2 UTF-16-единицы).
HTTP_OK = 200
_MAX_BMP_CODEPOINT = 0xFFFF


@dataclass(frozen=True)
class TgEntity:
    """Разметка в тексте; offset/length — в UTF-16 code units, как шлёт Telegram."""

    type: str
    offset: int
    length: int


@dataclass(frozen=True)
class TgChat:
    id: int


@dataclass(frozen=True)
class TgMessage:
    message_id: int
    date: int
    chat: TgChat
    text: str | None = None
    entities: tuple[TgEntity, ...] = ()


@dataclass(frozen=True)
class TgUpdate:
    update_id: int
    message: TgMessage | None = None
    edited_message: TgMessage | None = None


@dataclass
class TelegramUnavailable(Exception):
    """Bot API не ответил или отказал."""

    method: str
    status: int | None = None

    def __str__(self) -> str:
        return f'Bot API недоступен: {self.method} (статус {self.status})'


@dataclass
class TelegramResponseInvalid(Exception):
    """Bot API ответил не по контракту."""

    method: str

    def __str__(self) -> str:
        return f'Bot API ответил невалидно: {self.method}'


def utf16_span(text: str, offset: int, length: int) -> tuple[int, int]:
    """Переводит UTF-16-единицы Telegram в индексы срезов Python (code points).

    Вне-BMP символы (эмодзи) занимают две UTF-16-единицы, но один code point:
    без пересчёта срезы по offset/length съезжают на каждом эмодзи до тэга.
    """
    units = 0
    start: int | None = None
    for idx, char in enumerate(text):
        if units == offset:
            start = idx
            break
        units += 2 if ord(char) > _MAX_BMP_CODEPOINT else 1
    if start is None:
        return (len(text), len(text))
    units = 0
    for end in range(start, len(text)):
        if units == length:
            return (start, end)
        units += 2 if ord(text[end]) > _MAX_BMP_CODEPOINT else 1
    return (start, len(text))


class TelegramClient(Messenger):
    """Реализация ABC Messenger поверх Bot API; владеет контрактом апдейтов."""

    def __init__(self, settings: TelegramSettings, logger: logging.Logger) -> None:
        self._settings = settings
        self._logger = logger
        self._session = requests.Session()
        self._update_adapter: TypeAdapter[TgUpdate] = TypeAdapter(TgUpdate)
        self._updates_adapter: TypeAdapter[list[TgUpdate]] = TypeAdapter(list[TgUpdate])

    def send_message(self, chat_id: int, text: str) -> None:
        self._call(
            'sendMessage',
            json_payload={'chat_id': chat_id, 'text': text, 'parse_mode': 'HTML'},
        )

    def send_sticker(self, chat_id: int, sticker: str) -> None:
        self._call('sendSticker', json_payload={'chat_id': chat_id, 'sticker': sticker})

    def send_document(self, chat_id: int, file_name: str, content: bytes) -> None:
        self._call(
            'sendDocument',
            form={'chat_id': chat_id, 'caption': file_name},
            files={'document': (file_name, content)},
        )

    def send_answer(self, chat_id: int, answer: TextAnswer | FileAnswer) -> None:
        """Доставка ответа: стикер по оттенку, текст, затем файл (as-is порядок)."""
        sticker = STICKERS.get(answer.flavor)
        if sticker is not None:
            self.send_sticker(chat_id, sticker)
        self.send_message(chat_id, answer.text)
        if isinstance(answer, FileAnswer):
            self.send_document(chat_id, answer.file_name, answer.content)

    def parse_update(self, payload: object) -> TgUpdate:
        """Проверяет тело вебхука/getUpdates по контракту Bot API."""
        return self._update_adapter.validate_python(payload)

    def get_updates(self, offset: int, timeout: int) -> list[TgUpdate]:
        body = self._call(
            'getUpdates', json_payload={'offset': offset, 'timeout': timeout}
        )
        return self._updates_adapter.validate_python(body['result'])

    def delete_webhook(self) -> None:
        """Снимает вебхук: getUpdates конфликтует с активным вебхуком."""
        self._call('deleteWebhook', json_payload={})

    def _call(
        self,
        method: str,
        *,
        # Any: значения тела запроса Bot API произвольны, их типизацию держит requests
        json_payload: dict[str, Any] | None = None,
        form: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """POST к Bot API; сетевые сбои и отказ API — исключения интеграции."""
        url = f'{self._settings.API_URL}/bot{self._settings.BOT_TOKEN}/{method}'
        try:
            response = self._session.post(
                url,
                json=json_payload,
                data=form,
                files=files,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as ex:
            raise TelegramUnavailable(method=method) from ex
        if response.status_code != HTTP_OK:
            raise TelegramUnavailable(method=method, status=response.status_code)
        try:
            # Any: сырой JSON Bot API, структура проверяется сразу ниже
            body: Any = response.json()
        except ValueError as ex:
            raise TelegramResponseInvalid(method=method) from ex
        if not isinstance(body, dict):
            raise TelegramResponseInvalid(method=method)
        checked = cast('dict[str, Any]', body)
        if checked.get('ok') is not True:
            raise TelegramResponseInvalid(method=method)
        self._logger.debug('Bot API %s: ok', method)
        return checked
