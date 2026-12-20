"""Тесты репозитория сообщений против тестовой Postgres."""

from collections.abc import Callable
from datetime import UTC, date, datetime

import pytest

from duplicatus.app.domain.message import (
    HeresyTagMalformed,
    Message,
    MessagesRepo,
)
from duplicatus.infra.db.constants import DbEngine
from duplicatus.infra.db.repos.messages_repo import PgMessagesRepo


def _message(
    chat_id: int,
    message_id: int,
    *,
    tag: str = '#ересь',
    box: int | None = 9854,
    day: date = date(2026, 12, 20),
    text: str = ' тайник',
) -> Message:
    """Фабрика агрегата: дефолты и точечные переопределения."""
    return Message(
        chat_id=chat_id,
        message_id=message_id,
        tag=tag,
        sent_at=datetime(day.year, day.month, day.day, 12, 0, tzinfo=UTC),
        box=box,
        text=text,
        parcels=['12345678-1234-56'],
        date=day,
    )


def _rows_count(raw_db: DbEngine, chat_id: int) -> int:
    count = raw_db.query(
        'SELECT COUNT(*) FROM duplicatus.messages WHERE chat_id = %(chat_id)s',
        static=True,
    ).scalar(chat_id=chat_id)
    assert isinstance(count, int)
    return count


def test_save_and_find_roundtrip(
    any_messages_repo: MessagesRepo, chat_id: int, db_engine: DbEngine
) -> None:
    with db_engine.transaction():
        saved = any_messages_repo.save(_message(chat_id, 1))
    assert saved.inner_id is not None
    found = any_messages_repo.find(
        Message.heresy_repeat(
            chat_id=chat_id, tag='#ересь', box=9854, since=date(2026, 1, 1)
        )
    )
    assert found == [saved]


def test_save_upsert_is_idempotent(
    pg_messages_repo: PgMessagesRepo,
    chat_id: int,
    db_engine: DbEngine,
    raw_db: DbEngine,
) -> None:
    with db_engine.transaction():
        pg_messages_repo.save(_message(chat_id, 1, text=' первый'))
        pg_messages_repo.save(_message(chat_id, 1, text=' второй'))
    assert _rows_count(raw_db, chat_id) == 1
    found = pg_messages_repo.find(
        Message.heresy_repeat(
            chat_id=chat_id, tag='#ересь', box=9854, since=date(2026, 1, 1)
        )
    )
    assert len(found) == 1
    assert found[0].text == ' второй'


def test_save_invalid_aggregate_writes_nothing(
    pg_messages_repo: PgMessagesRepo, chat_id: int, raw_db: DbEngine
) -> None:
    broken = _message(chat_id, 1, tag='ересь-без-решётки')
    with pytest.raises(HeresyTagMalformed):
        pg_messages_repo.save(broken)
    assert _rows_count(raw_db, chat_id) == 0


def test_find_without_box_matches_nothing(
    any_messages_repo: MessagesRepo, chat_id: int, db_engine: DbEngine
) -> None:
    """Регрессия: критерий без бокса молча даёт пусто, а не роняет SQL.

    {{ param }} IS NOT NULL с None-параметром не даёт Postgres вывести тип
    («could not determine data type»), поэтому гвард — на колонку, не на параметр.
    """
    with db_engine.transaction():
        any_messages_repo.save(_message(chat_id, 1))
    found = any_messages_repo.find(
        Message.heresy_repeat(
            chat_id=chat_id, tag='#ересь', box=None, since=date(2026, 1, 1)
        )
    )
    assert found == []


def test_criteria_combinations_match_domain(
    pg_messages_repo: PgMessagesRepo,
    messages_factory: Callable[..., Message],
    chat_id: int,
) -> None:
    seeded = [
        messages_factory(1, box=9854, day=date(2026, 12, 19)),
        messages_factory(2, box=9854, day=date(2026, 12, 18)),
        messages_factory(3, box=1111, day=date(2026, 12, 18)),
        messages_factory(4, box=9854, day=date(2026, 10, 1)),
    ]
    criteria = Message.heresy_repeat(
        chat_id=chat_id, tag='#ересь', box=9854, since=date(2026, 11, 1)
    )
    other_box = Message.heresy_repeat(
        chat_id=chat_id, tag='#ересь', box=1111, since=date(2026, 11, 1)
    )
    for combo in (criteria, criteria & ~other_box, criteria | other_box):
        expected = [m for m in seeded if combo.is_satisfied_by(m)]
        found = pg_messages_repo.find(combo)
        assert found == expected
