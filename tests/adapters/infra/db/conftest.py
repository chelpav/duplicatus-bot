"""Фикстуры репозиториев, гейтвеев и фабрика данных адаптера БД."""

import random
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime

import pytest

from duplicatus.app.domain.message import Message, MessagesRepo
from duplicatus.infra.db.constants import DbEngine
from duplicatus.infra.db.gateways.annulation import PgAnnulationGateway
from duplicatus.infra.db.gateways.daily_annulations import PgDailyAnnulationsGateway
from duplicatus.infra.db.gateways.full_stats import PgFullStatsGateway
from duplicatus.infra.db.gateways.messages import PgMessagesGateway
from duplicatus.infra.db.gateways.parcels import PgParcelsGateway
from duplicatus.infra.db.gateways.short_stats import PgShortStatsGateway
from duplicatus.infra.db.repos.messages_repo import PgMessagesRepo


@pytest.fixture
def pg_messages_repo(db_engine: DbEngine) -> PgMessagesRepo:
    return PgMessagesRepo(db=db_engine)


@pytest.fixture(params=['pg_messages_repo', 'messages_repo'])
def any_messages_repo(request: pytest.FixtureRequest) -> MessagesRepo:
    """Контракт: боевая реализация и in-memory из unit-тестов ведут себя одинаково."""
    return request.getfixturevalue(request.param)


@pytest.fixture
def pg_short_stats_gateway(db_engine: DbEngine) -> PgShortStatsGateway:
    return PgShortStatsGateway(db=db_engine)


@pytest.fixture
def pg_full_stats_gateway(db_engine: DbEngine) -> PgFullStatsGateway:
    return PgFullStatsGateway(db=db_engine)


@pytest.fixture
def pg_parcels_gateway(db_engine: DbEngine) -> PgParcelsGateway:
    return PgParcelsGateway(db=db_engine)


@pytest.fixture
def pg_messages_gateway(db_engine: DbEngine) -> PgMessagesGateway:
    return PgMessagesGateway(db=db_engine)


@pytest.fixture
def pg_annulation_gateway(db_engine: DbEngine) -> PgAnnulationGateway:
    return PgAnnulationGateway(db=db_engine)


@pytest.fixture
def pg_daily_annulations_gateway(
    db_engine: DbEngine,
) -> PgDailyAnnulationsGateway:
    return PgDailyAnnulationsGateway(db=db_engine)


@pytest.fixture
def chat_id() -> int:
    """Уникальный чат на тест: изоляция данных без ручных порядков очистки."""
    return -random.randrange(10**11, 10**12)


@pytest.fixture
def messages_factory(
    pg_messages_repo: PgMessagesRepo,
    db_engine: DbEngine,
    chat_id: int,
    raw_db: DbEngine,
) -> Iterator[Callable[..., Message]]:
    """Создаёт сообщения через репозиторий (инварианты + боевой маппинг).

    После теста удаляет только созданные этим тестом записи.
    """

    def _make(
        message_id: int,
        *,
        tag: str = '#ересь',
        box: int | None = 9854,
        day: date = date(2026, 12, 20),
        text: str = ' тайник',
        parcels: list[str] | None = None,
    ) -> Message:
        message = Message(
            chat_id=chat_id,
            message_id=message_id,
            tag=tag,
            sent_at=datetime(day.year, day.month, day.day, 12, 0, tzinfo=UTC),
            box=box,
            text=text,
            parcels=parcels if parcels is not None else ['12345678-1234-56'],
            date=day,
        )
        with db_engine.transaction():
            pg_messages_repo.save(message)
        return message

    yield _make
    raw_db.query(
        'DELETE FROM duplicatus.messages WHERE chat_id = %(chat_id)s',
        static=True,
    ).execute(chat_id=chat_id)
