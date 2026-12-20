"""Сборка xlsx-отчётов в байты: техническая логика бизнеса слоя app.

Функции принимают выборки простыми кортежами (раскладка исходного бота):
    full_stats  — (тэг, постомат, дата), отсортировано по тэгу, постомату, дате;
    annulations — (тэг, номера посылок);
    parcels     — (тэг, постомат, дата, номера посылок);
    messages    — (дата, постомат, текст) и имя листа.
"""

from collections.abc import Sequence
from datetime import date
from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

CellValue = str | int | date | None


def _active_sheet(wb: Workbook) -> Worksheet:
    """Активный лист свежего Workbook; типизация openpyxl допускает None/chartsheet."""
    ws = wb.active
    if not isinstance(ws, Worksheet):
        raise TypeError('у Workbook нет активного листа')
    return ws


def _new_sheet(wb: Workbook, title: str) -> Worksheet:
    """Новый лист; типизация openpyxl возвращает объединение с None/chartsheet."""
    ws = wb.create_sheet(title)
    if not isinstance(ws, Worksheet):
        raise TypeError(f'лист {title} не создан')
    return ws


def _put(ws: Worksheet, row_idx: int, col: int, value: CellValue) -> None:
    """Ячейки отчётов не объединяются: MergedCell из типизации openpyxl исключаем."""
    cell = ws.cell(row_idx, col)
    if isinstance(cell, MergedCell):
        raise TypeError(f'ячейка ({row_idx}, {col}) объединена — не ожидалось')
    cell.value = value


def full_stats(rows: Sequence[tuple[str, int, date]]) -> bytes:
    """Полная стата: лист на тэг; строка — постомат, количество, даты в строку."""
    if not rows:
        raise ValueError('пустая выборка — отчёт не собирается')
    wb = Workbook()
    wb.iso_dates = True
    ws = _active_sheet(wb)
    ws.title = rows[0][0].lower()
    box = rows[0][1]
    _put(ws, 1, 1, box)
    _put(ws, 1, 3, rows[0][2])
    row_idx = 1
    col = 3
    max_col = 3
    count = 1
    for tag, next_box, day in rows[1:]:
        if tag.lower() != ws.title:
            _put(ws, row_idx, 2, count)
            _set_widths(ws, max_col)
            ws = _new_sheet(wb, tag.lower())
            box = next_box
            row_idx, col, count, max_col = 1, 3, 1, 3
            _put(ws, row_idx, 1, box)
            _put(ws, row_idx, col, day)
        elif next_box != box:
            _put(ws, row_idx, 2, count)
            box = next_box
            row_idx += 1
            col = 3
            count = 1
            _put(ws, row_idx, 1, box)
            _put(ws, row_idx, col, day)
        else:
            count += 1
            col += 1
            max_col = max(max_col, col)
            _put(ws, row_idx, col, day)
    _put(ws, row_idx, 2, count)
    _set_widths(ws, max_col)
    return _save(wb)


def annulations(rows: Sequence[tuple[str, Sequence[str]]]) -> bytes:
    """Аннуляции: лист на тэг, одна колонка — номера посылок."""
    if not rows:
        raise ValueError('пустая выборка — отчёт не собирается')
    wb = Workbook()
    wb.iso_dates = True
    ws = _active_sheet(wb)
    ws.title = rows[0][0].lower()
    row_idx = 1
    for tag, parcels in rows:
        if tag.lower() != ws.title:
            ws = _new_sheet(wb, tag.lower())
            row_idx = 1
        for parcel in parcels:
            _put(ws, row_idx, 1, parcel)
            row_idx += 1
    return _save(wb)


def parcels(rows: Sequence[tuple[str, int, date, Sequence[str]]]) -> bytes:
    """Посылки: лист на тэг; строки — посылка, дата, постомат."""
    if not rows:
        raise ValueError('пустая выборка — отчёт не собирается')
    wb = Workbook()
    wb.iso_dates = True
    wb.remove(_active_sheet(wb))
    ws: Worksheet | None = None
    row_idx = 1
    for tag, box, day, parcel_list in rows:
        if ws is None or tag.lower() != ws.title:
            ws = _new_sheet(wb, tag.lower())
            _set_widths(ws, 3, widths=(28, 16, 16))
            row_idx = 1
        for parcel in parcel_list:
            _put(ws, row_idx, 1, parcel)
            _put(ws, row_idx, 2, day)
            _put(ws, row_idx, 3, box)
            row_idx += 1
    return _save(wb)


def messages(rows: Sequence[tuple[date, int | None, str]], tag: str) -> bytes:
    """Сообщения по тэгу: один лист; колонки — дата, постомат, текст в строку."""
    wb = Workbook()
    wb.iso_dates = True
    ws = _active_sheet(wb)
    ws.title = tag
    for row_idx, (day, box, text) in enumerate(rows, start=1):
        _put(ws, row_idx, 1, day)
        _put(ws, row_idx, 2, box)
        _put(ws, row_idx, 3, text.replace('\n', ' '))
    _set_widths(ws, 3, widths=(16, 16, 70))
    return _save(wb)


def _set_widths(ws: Worksheet, last_col: int, widths: tuple[int, ...] = (16,)) -> None:
    for col in range(1, last_col + 1):
        width = widths[col - 1] if col <= len(widths) else widths[-1]
        ws.column_dimensions[get_column_letter(col)].width = width


def _save(wb: Workbook) -> bytes:
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
