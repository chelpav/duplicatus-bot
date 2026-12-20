"""Отчёт по посылкам файлом xlsx."""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, timedelta
from typing import ClassVar

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.reports import xlsx


@dataclass(frozen=True)
class ParcelsParams:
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
class ParcelsRow:
    tag: str
    box: int
    date: date
    parcels: list[str]


class ParcelsGateway(ABC):
    @abstractmethod
    def rows(self, chat_id: int, tag: str | None, since: date) -> list[ParcelsRow]: ...


class GetParcelsReport:
    """Посылки за период: лист на тэг, строки — посылка, дата, постомат."""

    def __init__(self, gateway: ParcelsGateway, logger: logging.Logger) -> None:
        self._gateway = gateway
        self._logger = logger

    def run(self, params: ParcelsParams) -> TextAnswer | FileAnswer:
        since = date.today() - timedelta(days=params.interval_days)
        rows = self._gateway.rows(chat_id=params.chat_id, tag=params.tag, since=since)
        if not rows:
            self._logger.info('Посылок нет за %s дней', params.interval_days)
            return TextAnswer(
                text=lexicon.NOTHING_FOUND_TEXT, flavor=AnswerFlavor.nothing
            )
        text = f'Готовлю отчет по посылкам за {params.interval_days}'
        if params.tag:
            text += f' по тэгу {params.tag}'
        content = xlsx.parcels(
            [(row.tag, row.box, row.date, row.parcels) for row in rows]
        )
        return FileAnswer(
            text=text,
            flavor=AnswerFlavor.heart,
            file_name='parcels.xlsx',
            content=content,
        )
