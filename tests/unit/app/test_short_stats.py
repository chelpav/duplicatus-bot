"""Юнит-тесты запроса краткой статы."""

import logging
from datetime import date

import pytest

from duplicatus.app.answers import AnswerFlavor, TextAnswer
from duplicatus.app.queries.stats.short_stats import (
    GetShortStats,
    ShortStatsGateway,
    ShortStatsParams,
    ShortStatsRow,
)

CHAT_ID = -1001323526082


class FakeShortStatsGateway(ShortStatsGateway):
    def __init__(self, rows: list[ShortStatsRow]) -> None:
        self._rows = rows

    def recent(
        self, chat_id: int, tag: str | None, box: int | None, since: date
    ) -> list[ShortStatsRow]:
        return self._rows


def _query(gateway: ShortStatsGateway, logger: logging.Logger) -> GetShortStats:
    return GetShortStats(gateway=gateway, logger=logger)


def test_without_tag_and_box_nothing_is_searched(logger: logging.Logger) -> None:
    answer = _query(FakeShortStatsGateway([]), logger).run(
        ShortStatsParams(chat_id=CHAT_ID)
    )
    assert isinstance(answer, TextAnswer)
    assert answer.text == 'Стата за 60 дней ничего не найдено'
    assert answer.flavor is AnswerFlavor.nothing


def test_by_tag_returns_total_and_top10(logger: logging.Logger) -> None:
    rows = [
        ShortStatsRow(label='9854', date=date(2026, 12, day)) for day in range(1, 13)
    ]
    answer = _query(FakeShortStatsGateway(rows), logger).run(
        ShortStatsParams(chat_id=CHAT_ID, tag='ересь')
    )
    assert isinstance(answer, TextAnswer)
    assert answer.text.startswith('Стата за 60 дней по тэгу ересь')
    assert 'общее количество 12' in answer.text
    # заголовок + количество + топ-10 строк
    assert len(answer.text.split('\n')) == 12
    assert answer.flavor is AnswerFlavor.heart


def test_by_box_formats_label_date_pairs(logger: logging.Logger) -> None:
    rows = [ShortStatsRow(label='#ересь', date=date(2026, 12, 19))]
    answer = _query(FakeShortStatsGateway(rows), logger).run(
        ShortStatsParams(chat_id=CHAT_ID, box=9854)
    )
    assert isinstance(answer, TextAnswer)
    assert answer.text.endswith('#ересь 2026-12-19')
    assert 'по боксу 9854' in answer.text


def test_empty_selection_nothing_found(logger: logging.Logger) -> None:
    answer = _query(FakeShortStatsGateway([]), logger).run(
        ShortStatsParams(chat_id=CHAT_ID, tag='ересь')
    )
    assert isinstance(answer, TextAnswer)
    assert answer.text.endswith('ничего не найдено')
    assert answer.flavor is AnswerFlavor.nothing


def test_params_reject_zero_interval() -> None:
    with pytest.raises(ValueError, match='период'):
        ShortStatsParams(chat_id=CHAT_ID, interval_days=0)


def test_params_accept_boundary_interval() -> None:
    params = ShortStatsParams(chat_id=CHAT_ID, interval_days=3650)
    assert params.interval_days == 3650


def test_params_reject_interval_above_boundary() -> None:
    with pytest.raises(ValueError, match='период'):
        ShortStatsParams(chat_id=CHAT_ID, interval_days=3651)
