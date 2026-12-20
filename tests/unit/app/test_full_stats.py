"""Юнит-тесты запроса полной статы (файл xlsx)."""

import logging
from datetime import date, datetime
from io import BytesIO

from openpyxl import load_workbook

from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.queries.stats.full_stats import (
    FullStatsGateway,
    FullStatsParams,
    FullStatsRow,
    GetFullStats,
)

CHAT_ID = -1001323526082


class FakeFullStatsGateway(FullStatsGateway):
    def __init__(self, rows: list[FullStatsRow]) -> None:
        self._rows = rows

    def rows(self, chat_id: int, tag: str | None, since: date) -> list[FullStatsRow]:
        return self._rows


def _as_date(value: object) -> date:
    if isinstance(value, datetime):
        return value.date()
    assert isinstance(value, date)
    return value


def test_empty_stats_is_text_answer(logger: logging.Logger) -> None:
    answer = GetFullStats(gateway=FakeFullStatsGateway([]), logger=logger).run(
        FullStatsParams(chat_id=CHAT_ID, tag='ересь')
    )
    assert isinstance(answer, TextAnswer)
    assert answer.flavor is AnswerFlavor.nothing
    assert answer.text == 'Ничего не найдено'


def test_full_stats_file_layout(logger: logging.Logger) -> None:
    rows = [
        FullStatsRow(tag='#ересь', box=9854, date=date(2026, 12, 19)),
        FullStatsRow(tag='#ересь', box=9854, date=date(2026, 12, 18)),
        FullStatsRow(tag='#ересь', box=1111, date=date(2026, 12, 18)),
        FullStatsRow(tag='#иная', box=42, date=date(2026, 12, 17)),
    ]
    answer = GetFullStats(gateway=FakeFullStatsGateway(rows), logger=logger).run(
        FullStatsParams(chat_id=CHAT_ID, tag='ересь')
    )
    assert isinstance(answer, FileAnswer)
    assert answer.file_name == 'stats.xlsx'
    assert answer.flavor is AnswerFlavor.wow
    assert answer.text == 'Готовлю стату за 60 по тэгу ересь'

    wb = load_workbook(BytesIO(answer.content))
    assert wb.sheetnames == ['#ересь', '#иная']
    ws = wb['#ересь']
    assert ws.cell(1, 1).value == 9854
    assert ws.cell(1, 2).value == 2
    assert _as_date(ws.cell(1, 3).value) == date(2026, 12, 19)
    assert _as_date(ws.cell(1, 4).value) == date(2026, 12, 18)
    assert ws.cell(2, 1).value == 1111
    assert ws.cell(2, 2).value == 1
    assert _as_date(ws.cell(2, 3).value) == date(2026, 12, 18)


def test_full_stats_without_tag_text(logger: logging.Logger) -> None:
    rows = [FullStatsRow(tag='#ересь', box=1, date=date(2026, 12, 19))]
    answer = GetFullStats(gateway=FakeFullStatsGateway(rows), logger=logger).run(
        FullStatsParams(chat_id=CHAT_ID)
    )
    assert isinstance(answer, FileAnswer)
    assert answer.text == 'Готовлю полную стату за 60'
