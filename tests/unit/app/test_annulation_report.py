"""Юнит-тесты отчёта по аннуляциям за дату (файл xlsx)."""

import logging
from collections.abc import Sequence
from datetime import date
from io import BytesIO

from openpyxl import load_workbook

from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.domain.message import ANNULATION_TAGS as DOMAIN_TAGS
from duplicatus.app.queries.annulation.annulation_report import (
    ANNULATION_TAGS,
    AnnulationGateway,
    AnnulationParams,
    AnnulationRow,
    GetAnnulationReport,
)

CHAT_ID = -1001323526082


class FakeAnnulationGateway(AnnulationGateway):
    def __init__(self, rows: list[AnnulationRow]) -> None:
        self._rows = rows

    def rows(
        self, chat_id: int, on_date: date, tags: Sequence[str]
    ) -> list[AnnulationRow]:
        return self._rows


def test_empty_selection_is_text_answer(logger: logging.Logger) -> None:
    answer = GetAnnulationReport(gateway=FakeAnnulationGateway([]), logger=logger).run(
        AnnulationParams(chat_id=CHAT_ID, on_date=date(2026, 12, 20))
    )
    assert isinstance(answer, TextAnswer)
    assert answer.flavor is AnswerFlavor.nothing
    assert answer.text == 'Ничего не найдено'


def test_annulation_file_layout(logger: logging.Logger) -> None:
    rows = [
        AnnulationRow(tag='#испорчен', parcels=['12345678-1234-56', '11']),
        AnnulationRow(tag='#негабарит', parcels=['87654321-4321-87']),
    ]
    answer = GetAnnulationReport(
        gateway=FakeAnnulationGateway(rows), logger=logger
    ).run(AnnulationParams(chat_id=CHAT_ID, on_date=date(2026, 12, 20)))
    assert isinstance(answer, FileAnswer)
    assert answer.file_name == 'annulations_2026-12-20.xlsx'
    assert answer.flavor is AnswerFlavor.heart
    assert answer.text == 'Готовлю аннуляции за 2026-12-20'

    wb = load_workbook(BytesIO(answer.content))
    assert wb.sheetnames == ['#испорчен', '#негабарит']
    assert wb['#испорчен'].cell(1, 1).value == '12345678-1234-56'
    assert wb['#испорчен'].cell(2, 1).value == '11'
    assert wb['#негабарит'].cell(1, 1).value == '87654321-4321-87'


def test_annulation_tags_match_domain_set() -> None:
    """Запрос хранит собственную копию набора (CQRS), но набор тот же."""
    assert ANNULATION_TAGS == DOMAIN_TAGS
