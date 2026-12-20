"""E2E задач планировщика: ежедневные команды бота против заглушки Bot API."""

import random
from collections.abc import Callable, Iterator
from datetime import date, datetime, time, tzinfo
from typing import TYPE_CHECKING, Any, cast
from zoneinfo import ZoneInfo

import pytest
from classic.scheduler import ScheduledJob, Scheduler
from falcon import testing
from freezegun import freeze_time

from duplicatus.app import lexicon
from duplicatus.app.commands.daily.send_daily_annulation import (
    SendDailyAnnulation,
    SendDailyAnnulationParams,
)
from duplicatus.app.commands.daily.send_everyday_message import (
    SendEverydayMessage,
    SendEverydayMessageParams,
)
from duplicatus.app.domain.message import ANNULATION_TIME_SHIFT
from duplicatus.infra.db.constants import DbEngine

if TYPE_CHECKING:
    # Заглушка живёт в conftest, pytest подставляет её по имени фикстуры
    from tests.composites.conftest import TelegramStub

# День, на котором замораживается время: отчёты детерминированы в любое время суток.
FROZEN_DAY = date(2026, 12, 20)

# Полдень Москвы: дата отчёта не зависит от таймзоны машины, где идут тесты.
FROZEN_MOMENT = datetime(
    FROZEN_DAY.year,
    FROZEN_DAY.month,
    FROZEN_DAY.day,
    12,
    0,
    tzinfo=ZoneInfo('Europe/Moscow'),
)

# Тот же секрет, что в фикстуре test_env.
SECRET = 'e2e-secret'


def _sent_for(day: date) -> datetime:
    """Метка отправки, при которой аннуляция попадает в отчёт дня (сдвиг домена)."""
    at_day = datetime.combine(day, time(10, 0), tzinfo=ZoneInfo('Europe/Moscow'))
    return at_day - ANNULATION_TIME_SHIFT


def _annulation(chat_id: int, tag: str, box: int, sent: datetime) -> dict[str, object]:
    """Апдейт с тэгом аннуляции; pre-блок делает тэг распознаваемым (хак as-is)."""
    return {
        'update_id': random.randrange(10**9),
        'message': {
            'message_id': random.randrange(1, 10**6),
            'date': int(sent.timestamp()),
            'chat': {'id': chat_id},
            'text': f'{tag} {box} 12345678-1234-56',
            'entities': [{'type': 'pre', 'offset': 0, 'length': 1}],
        },
    }


def _post(webhook: testing.TestClient, payload: dict[str, object]) -> testing.Result:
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


def test_daily_annulation_sends_file(
    webhook: testing.TestClient,
    telegram_stub: TelegramStub,
    send_daily_annulation: SendDailyAnnulation,
    cleanup_chat: int,
) -> None:
    chat_id = cleanup_chat
    for tag, box in (('#испорчен', 9854), ('#демонтирован', 9855)):
        response = _post(webhook, _annulation(chat_id, tag, box, _sent_for(FROZEN_DAY)))
        assert response.status_code == 200
    before = len(telegram_stub.calls)
    with freeze_time(FROZEN_MOMENT):
        send_daily_annulation.run(SendDailyAnnulationParams(chat_id=chat_id))
    calls = telegram_stub.calls[before:]
    assert [call.method for call in calls] == [
        'sendSticker',
        'sendMessage',
        'sendDocument',
    ]
    assert calls[1].payload is not None
    assert calls[1].payload['text'] == f'Готовлю аннуляцию за {FROZEN_DAY}'
    assert b'annulations' in calls[2].body


def test_daily_annulation_empty_day_answers_message(
    send_daily_annulation: SendDailyAnnulation,
    telegram_stub: TelegramStub,
    chat_id: int,
) -> None:
    before = len(telegram_stub.calls)
    with freeze_time(FROZEN_MOMENT):
        send_daily_annulation.run(SendDailyAnnulationParams(chat_id=chat_id))
    calls = telegram_stub.calls[before:]
    assert [call.method for call in calls] == ['sendMessage']
    assert calls[0].payload is not None
    assert calls[0].payload['text'] == f'annulations_{FROZEN_DAY} is empty'


def test_everyday_message_sent(
    send_everyday_message: SendEverydayMessage,
    telegram_stub: TelegramStub,
    chat_id: int,
) -> None:
    before = len(telegram_stub.calls)
    send_everyday_message.run(SendEverydayMessageParams(chat_id=chat_id))
    calls = telegram_stub.calls[before:]
    assert [call.method for call in calls] == ['sendMessage']
    assert calls[0].payload is not None
    assert calls[0].payload['text'] == lexicon.EVERYDAY_TEXT


class FakeScheduler(Scheduler):
    """Записывает регистрации by_cron; задачи не запускаются."""

    def __init__(self) -> None:
        self.crons: list[tuple[str, object, dict[str, object] | None]] = []

    def by_cron(
        self,
        schedule: str,
        job: Callable[..., Any],
        args: tuple[Any, ...] | None = None,
        kwargs: dict[str, Any] | None = None,
        tz: tzinfo | None = None,
    ) -> ScheduledJob:
        del args, tz
        self.crons.append((schedule, job, kwargs))
        # задачи не запускаются: важен только факт регистрации
        return cast('ScheduledJob', None)  # pyright: ignore[reportReturnType]  # фейку нечего возвращать: боевой by_cron строит задачу планировщика


def test_register_tasks_registers_both_daily_jobs(test_env: None) -> None:
    from duplicatus.composites.app.commands.daily.send_daily_annulation import (
        send_daily_annulation,
    )
    from duplicatus.composites.app.commands.daily.send_everyday_message import (
        send_everyday_message,
    )
    from duplicatus.composites.interfaces.bot_scheduler.scheduler import register_tasks
    from duplicatus.composites.interfaces.bot_scheduler.settings import settings

    fake = FakeScheduler()
    registered = register_tasks(fake)
    assert registered is fake
    assert fake.crons == [
        (
            settings.ANNULATION_CRON,
            send_daily_annulation.run,
            {'params': SendDailyAnnulationParams(chat_id=settings.CHAT_ID)},
        ),
        (
            settings.EVERYDAY_CRON,
            send_everyday_message.run,
            {'params': SendEverydayMessageParams(chat_id=settings.CHAT_ID)},
        ),
    ]
