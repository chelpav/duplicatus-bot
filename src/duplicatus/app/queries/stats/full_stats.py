"""Полная статистика файлом xlsx."""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, timedelta
from typing import ClassVar

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.reports import xlsx


@dataclass(frozen=True)
class FullStatsParams:
    chat_id: int
    tag: str | None = None
    interval_days: int = lexicon.DEFAULT_INTERVAL_DAYS

    MAX_INTERVAL_DAYS: ClassVar[int] = 3650

    def __post_init__(self) -> None:
        if not 0 < self.interval_days <= self.MAX_INTERVAL_DAYS:
            raise ValueError(
                f'период должен быть от 1 до {self.MAX_INTERVAL_DAYS} дней'
            )


@dataclass(frozen=True)
class FullStatsRow:
    tag: str
    box: int
    date: date


class FullStatsGateway(ABC):
    @abstractmethod
    def rows(
        self, chat_id: int, tag: str | None, since: date
    ) -> list[FullStatsRow]: ...


class GetFullStats:
    """Полная стата: лист на тэг, строка на бокс, колонки — даты событий."""

    def __init__(self, gateway: FullStatsGateway, logger: logging.Logger) -> None:
        self._gateway = gateway
        self._logger = logger

    def run(self, params: FullStatsParams) -> TextAnswer | FileAnswer:
        since = date.today() - timedelta(days=params.interval_days)
        rows = self._gateway.rows(chat_id=params.chat_id, tag=params.tag, since=since)
        if not rows:
            self._logger.info('Полная стата пуста за %s дней', params.interval_days)
            return TextAnswer(
                text=lexicon.NOTHING_FOUND_TEXT, flavor=AnswerFlavor.nothing
            )
        text = (
            f'Готовлю стату за {params.interval_days} по тэгу {params.tag}'
            if params.tag
            else f'Готовлю полную стату за {params.interval_days}'
        )
        content = xlsx.full_stats([(row.tag, row.box, row.date) for row in rows])
        return FileAnswer(
            text=text,
            flavor=AnswerFlavor.wow,
            file_name='stats.xlsx',
            content=content,
        )
