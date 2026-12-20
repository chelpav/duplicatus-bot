"""Юнит-тесты отчёта по посылкам (файл xlsx)."""

import logging
from datetime import date
from io import BytesIO

from openpyxl import load_workbook

from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.queries.parcels.parcels_report import (
    GetParcelsReport,
    ParcelsGateway,
    ParcelsParams,
    ParcelsRow,
)

CHAT_ID = -1001323526082


class FakeParcelsGateway(ParcelsGateway):
    def __init__(self, rows: list[ParcelsRow]) -> None:
        self._rows = rows

    def rows(self, chat_id: int, tag: str | None, since: date) -> list[ParcelsRow]:
        return self._rows


def test_empty_selection_is_text_answer(logger: logging.Logger) -> None:
    answer = GetParcelsReport(gateway=FakeParcelsGateway([]), logger=logger).run(
        ParcelsParams(chat_id=CHAT_ID, tag='негабарит')
    )
    assert isinstance(answer, TextAnswer)
    assert answer.flavor is AnswerFlavor.nothing


def test_parcels_file_layout_and_first_row_kept(logger: logging.Logger) -> None:
    """Регрессия as-is §10.6: первая запись выборки больше не теряется."""
    rows = [
        ParcelsRow(
            tag='#негабарит',
            box=9854,
            date=date(2026, 12, 19),
            parcels=['12345678-1234-56', 'pl-abc123def'],
        ),
        ParcelsRow(
            tag='#испорчен',
            box=1111,
            date=date(2026, 12, 18),
            parcels=['87654321-4321-87'],
        ),
    ]
    answer = GetParcelsReport(gateway=FakeParcelsGateway(rows), logger=logger).run(
        ParcelsParams(chat_id=CHAT_ID, tag='негабарит')
    )
    assert isinstance(answer, FileAnswer)
    assert answer.file_name == 'parcels.xlsx'
    assert answer.flavor is AnswerFlavor.heart
    assert answer.text == 'Готовлю отчет по посылкам за 60 по тэгу негабарит'

    wb = load_workbook(BytesIO(answer.content))
    assert wb.sheetnames == ['#негабарит', '#испорчен']
    ws = wb['#негабарит']
    assert ws.cell(1, 1).value == '12345678-1234-56'
    assert ws.cell(2, 1).value == 'pl-abc123def'
    assert ws.cell(1, 3).value == 9854
