"""E2E вебхука: апдейт через собранный falcon до настоящей БД и заглушки Bot API."""

import random
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from falcon import testing

from duplicatus.app import lexicon
from duplicatus.infra.db.constants import DbEngine
from duplicatus.integrations.telegram.client import (
    TelegramClient,
    TelegramUnavailable,
)

if TYPE_CHECKING:
    # Заглушка живёт в conftest, pytest подставляет её по имени фикстуры
    from tests.composites.conftest import TelegramStub

# Тот же секрет, что в фикстуре test_env.
SECRET = 'e2e-secret'


def _update(
    chat_id: int, text: str, entities: list[dict[str, object]]
) -> dict[str, object]:
    return {
        'update_id': random.randrange(10**9),
        'message': {
            'message_id': random.randrange(1, 10**6),
            'date': int(datetime.now(tz=UTC).timestamp()),
            'chat': {'id': chat_id},
            'text': text,
            'entities': entities,
        },
    }


def _heresy(chat_id: int, box: int) -> dict[str, object]:
    return _update(
        chat_id, f'#ересь {box} тайник', [{'type': 'hashtag', 'offset': 0, 'length': 6}]
    )


def _post(webhook: testing.TestClient, payload: dict[str, object]) -> testing.Result:
    """POST апдейта с правильным секретом вебхука."""
    return webhook.simulate_post(
        '/updates', json=payload, headers={'X-Telegram-Bot-Api-Secret-Token': SECRET}
    )


@pytest.fixture
def chat_id() -> int:
    """Уникальный чат на тест: изоляция данных без ручных порядков очистки."""
    return -random.randrange(10**11, 10**12)


@pytest.fixture
def cleanup_chat(raw_db: DbEngine, chat_id: int) -> Iterator[int]:
    yield chat_id
    raw_db.query(
        'DELETE FROM duplicatus.messages WHERE chat_id = %(chat_id)s',
        static=True,
    ).execute(chat_id=chat_id)


def test_greet_answered_by_composite_bot(
    webhook: testing.TestClient,
    telegram_stub: TelegramStub,
    cleanup_chat: int,
) -> None:
    chat_id = cleanup_chat
    before = len(telegram_stub.calls)
    response = _post(webhook, _update(chat_id, 'хищник hello', []))
    assert response.status_code == 200
    calls = telegram_stub.calls[before:]
    assert [call.method for call in calls] == ['sendSticker', 'sendMessage']
    assert calls[1].payload is not None
    assert calls[1].payload['text'] == lexicon.GREETINGS_TEXT


def test_heresy_recorded_in_db(
    webhook: testing.TestClient,
    telegram_stub: TelegramStub,
    raw_db: DbEngine,
    cleanup_chat: int,
) -> None:
    chat_id = cleanup_chat
    before = len(telegram_stub.calls)
    response = _post(webhook, _heresy(chat_id, box=9854))
    assert response.status_code == 200
    count = raw_db.query(
        'SELECT COUNT(*) FROM duplicatus.messages WHERE chat_id = %(chat_id)s',
        static=True,
    ).scalar(chat_id=chat_id)
    assert isinstance(count, int)
    assert count == 1
    # ересь без повтора молчит: никаких обращений к Bot API
    assert len(telegram_stub.calls) == before


def test_heresy_repeat_warns_in_chat(
    webhook: testing.TestClient,
    telegram_stub: TelegramStub,
    cleanup_chat: int,
) -> None:
    chat_id = cleanup_chat
    _post(webhook, _heresy(chat_id, box=9854))
    before = len(telegram_stub.calls)
    response = _post(webhook, _heresy(chat_id, box=9854))
    assert response.status_code == 200
    calls = telegram_stub.calls[before:]
    assert [call.method for call in calls] == ['sendSticker', 'sendMessage']
    assert calls[1].payload is not None
    assert calls[1].payload['text'] == lexicon.heresy_warning(
        box=9854, tag='#ересь', count=2, interval_days=lexicon.DEFAULT_INTERVAL_DAYS
    )


def test_heresy_without_box_is_saved_silently(
    webhook: testing.TestClient,
    telegram_stub: TelegramStub,
    raw_db: DbEngine,
    cleanup_chat: int,
) -> None:
    """Регрессия живого прогона: ересь без постомата записывается, не падая.

    Тег без цифр после него -> box None; до фикса критерия такой поиск ронял
    SQL ошибкой «could not determine data type of parameter $3».
    """
    chat_id = cleanup_chat
    before = len(telegram_stub.calls)
    response = _post(
        webhook,
        _update(
            chat_id,
            '#ересь тайник',
            [{'type': 'hashtag', 'offset': 0, 'length': 6}],
        ),
    )
    assert response.status_code == 200
    count = raw_db.query(
        'SELECT COUNT(*) FROM duplicatus.messages WHERE chat_id = %(chat_id)s',
        static=True,
    ).scalar(chat_id=chat_id)
    assert isinstance(count, int)
    assert count == 1
    # без постомата нет и повтора: бот молчит
    assert len(telegram_stub.calls) == before


def test_wrong_secret_is_forbidden(
    webhook: testing.TestClient, cleanup_chat: int
) -> None:
    chat_id = cleanup_chat
    response = webhook.simulate_post(
        '/updates', json=_update(chat_id, 'хищник hello', [])
    )
    assert response.status_code == 403


def test_get_updates_is_retried(
    telegram_stub: TelegramStub, telegram_bot: TelegramClient
) -> None:
    """Аспект повторов из композита: три попытки чтения, затем отказ."""
    before = len(telegram_stub.calls)
    telegram_stub.fail_with(500)
    try:
        with pytest.raises(TelegramUnavailable):
            telegram_bot.get_updates(offset=0, timeout=0)
    finally:
        telegram_stub.restore()
    calls = telegram_stub.calls[before:]
    assert [call.method for call in calls] == ['getUpdates'] * 3
