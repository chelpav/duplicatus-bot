"""Юнит-тесты отчёта с текстами сообщений (файл xlsx)."""

import logging
from datetime import date
from io import BytesIO

from openpyxl import load_workbook

from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.queries.messages.messages_report import (
    GetMessagesReport,
    MessagesGateway,
    MessagesParams,
    MessagesRow,
)

CHAT_ID = -1001323526082


class FakeMessagesGateway(MessagesGateway):
    def __init__(self, rows: list[MessagesRow]) -> None:
        self._rows = rows

    def rows(self, chat_id: int, tag: str, since: date) -> list[MessagesRow]:
        return self._rows


def test_empty_selection_is_text_answer(logger: logging.Logger) -> None:
    answer = GetMessagesReport(gateway=FakeMessagesGateway([]), logger=logger).run(
        MessagesParams(chat_id=CHAT_ID)
    )
    assert isinstance(answer, TextAnswer)
    assert answer.flavor is AnswerFlavor.nothing


def test_messages_file_layout_and_default_tag(logger: logging.Logger) -> None:
    rows = [
        MessagesRow(date=date(2026, 12, 19), box=9854, text='тайник\nв подвале'),
    ]
    answer = GetMessagesReport(gateway=FakeMessagesGateway(rows), logger=logger).run(
        MessagesParams(chat_id=CHAT_ID)
    )
    assert isinstance(answer, FileAnswer)
    assert answer.file_name == 'messages.xlsx'
    assert answer.flavor is AnswerFlavor.heart
    assert answer.text == ('Готовлю отчет по сообщениям за 60 по тэгу #инвентаризация')

    wb = load_workbook(BytesIO(answer.content))
    assert wb.sheetnames == ['#инвентаризация']
    ws = wb['#инвентаризация']
    assert ws.cell(1, 2).value == 9854
    assert ws.cell(1, 3).value == 'тайник в подвале'


def test_explicit_tag_used_in_sheet_and_text(logger: logging.Logger) -> None:
    rows = [MessagesRow(date=date(2026, 12, 19), box=None, text='текст')]
    answer = GetMessagesReport(gateway=FakeMessagesGateway(rows), logger=logger).run(
        MessagesParams(chat_id=CHAT_ID, tag='демонтирован')
    )
    assert isinstance(answer, FileAnswer)
    assert '#демонтирован' in answer.text
    wb = load_workbook(BytesIO(answer.content))
    assert wb.sheetnames == ['#демонтирован']
