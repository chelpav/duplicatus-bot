"""Тесты гейтвеев выборок против тестовой Postgres."""

from collections.abc import Callable
from datetime import date

from duplicatus.app.domain.message import Message
from duplicatus.infra.db.gateways.annulation import PgAnnulationGateway
from duplicatus.infra.db.gateways.daily_annulations import PgDailyAnnulationsGateway
from duplicatus.infra.db.gateways.full_stats import PgFullStatsGateway
from duplicatus.infra.db.gateways.messages import PgMessagesGateway
from duplicatus.infra.db.gateways.parcels import PgParcelsGateway
from duplicatus.infra.db.gateways.short_stats import PgShortStatsGateway


def test_short_stats_by_tag_labels_are_boxes(
    pg_short_stats_gateway: PgShortStatsGateway,
    messages_factory: Callable[..., Message],
    chat_id: int,
) -> None:
    messages_factory(1, box=9854, day=date(2026, 12, 19))
    messages_factory(2, box=1111, day=date(2026, 12, 18))
    rows = pg_short_stats_gateway.recent(
        chat_id=chat_id, tag='ересь', box=None, since=date(2026, 12, 1)
    )
    assert [(row.label, row.date) for row in rows] == [
        ('9854', date(2026, 12, 19)),
        ('1111', date(2026, 12, 18)),
    ]


def test_short_stats_by_box_labels_are_tags(
    pg_short_stats_gateway: PgShortStatsGateway,
    messages_factory: Callable[..., Message],
    chat_id: int,
) -> None:
    messages_factory(1, tag='#ересь', box=9854, day=date(2026, 12, 19))
    rows = pg_short_stats_gateway.recent(
        chat_id=chat_id, tag=None, box=9854, since=date(2026, 12, 1)
    )
    assert [(row.label, row.date) for row in rows] == [('#ересь', date(2026, 12, 19))]


def test_short_stats_by_tag_and_box_has_no_labels(
    pg_short_stats_gateway: PgShortStatsGateway,
    messages_factory: Callable[..., Message],
    chat_id: int,
) -> None:
    messages_factory(1, box=9854, day=date(2026, 12, 19))
    rows = pg_short_stats_gateway.recent(
        chat_id=chat_id, tag='ересь', box=9854, since=date(2026, 12, 1)
    )
    assert [(row.label, row.date) for row in rows] == [(None, date(2026, 12, 19))]


def test_short_stats_empty_selection(
    pg_short_stats_gateway: PgShortStatsGateway, chat_id: int
) -> None:
    rows = pg_short_stats_gateway.recent(
        chat_id=chat_id, tag='ересь', box=None, since=date(2026, 12, 1)
    )
    assert rows == []


def test_full_stats_rows_and_tag_filter(
    pg_full_stats_gateway: PgFullStatsGateway,
    messages_factory: Callable[..., Message],
    chat_id: int,
) -> None:
    messages_factory(1, tag='#ересь', box=9854, day=date(2026, 12, 19))
    messages_factory(2, tag='#иная', box=42, day=date(2026, 12, 18))
    rows = pg_full_stats_gateway.rows(
        chat_id=chat_id, tag='ересь', since=date(2026, 12, 1)
    )
    assert [(row.tag, row.box, row.date) for row in rows] == [
        ('#ересь', 9854, date(2026, 12, 19))
    ]
    all_rows = pg_full_stats_gateway.rows(
        chat_id=chat_id, tag=None, since=date(2026, 12, 1)
    )
    assert len(all_rows) == 2


def test_parcels_rows_only_with_parcels(
    pg_parcels_gateway: PgParcelsGateway,
    messages_factory: Callable[..., Message],
    chat_id: int,
) -> None:
    messages_factory(1, tag='#негабарит', parcels=['12345678-1234-56'])
    messages_factory(2, tag='#ересь', parcels=[])
    rows = pg_parcels_gateway.rows(chat_id=chat_id, tag=None, since=date(2026, 12, 1))
    assert [(row.tag, row.parcels) for row in rows] == [
        ('#негабарит', ['12345678-1234-56'])
    ]


def test_messages_rows(
    pg_messages_gateway: PgMessagesGateway,
    messages_factory: Callable[..., Message],
    chat_id: int,
) -> None:
    messages_factory(1, tag='#инвентаризация', text=' текст', box=9854)
    messages_factory(2, tag='#иная', text=' другой', box=None)
    rows = pg_messages_gateway.rows(
        chat_id=chat_id, tag='#инвентаризация', since=date(2026, 12, 1)
    )
    assert [(row.date, row.box, row.text) for row in rows] == [
        (date(2026, 12, 20), 9854, ' текст')
    ]


def test_annulation_rows_by_date_and_tags(
    pg_annulation_gateway: PgAnnulationGateway,
    messages_factory: Callable[..., Message],
    chat_id: int,
) -> None:
    messages_factory(
        1,
        tag='#испорчен',
        day=date(2026, 12, 20),
        parcels=['12345678-1234-56'],
    )
    messages_factory(
        2, tag='#ересь', day=date(2026, 12, 20), parcels=['87654321-4321-87']
    )
    messages_factory(3, tag='#негабарит', day=date(2026, 12, 19), parcels=['11'])
    rows = pg_annulation_gateway.rows(
        chat_id=chat_id,
        on_date=date(2026, 12, 20),
        tags=['#испорчен', '#негабарит'],
    )
    assert [(row.tag, row.parcels) for row in rows] == [
        ('#испорчен', ['12345678-1234-56'])
    ]


def test_daily_annulation_row_without_box_is_included(
    pg_daily_annulations_gateway: PgDailyAnnulationsGateway,
    messages_factory: Callable[..., Message],
    chat_id: int,
) -> None:
    """Паритет со старым ботом: «#физдубль 38495161-0043-5» без постомата
    попадает в ежедневный отчёт — он фильтрует по тэгу и дате, не по боксам."""
    messages_factory(
        1,
        tag='#физдубль',
        day=date(2026, 12, 20),
        box=None,
        parcels=['38495161-0043-5'],
    )
    rows = pg_daily_annulations_gateway.rows(
        chat_id=chat_id,
        on_date=date(2026, 12, 20),
        tags=['#испорчен', '#физдубль'],
    )
    assert [(row.tag, row.parcels) for row in rows] == [
        ('#физдубль', ['38495161-0043-5'])
    ]
