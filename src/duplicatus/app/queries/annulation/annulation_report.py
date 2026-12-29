"""Отчёт по аннуляциям за дату, файлом xlsx."""

import logging
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.reports import xlsx

# Копия доменного набора тэгов-аннуляций: CQRS — запросы не импортируют домен.
ANNULATION_TAGS: tuple[str, ...] = (
    '#испорчен',
    '#негабарит',
    '#демонтирован',
    '#физдубль',
    '#витрина',
)


@dataclass(frozen=True)
class AnnulationParams:
    chat_id: int
    on_date: date


@dataclass(frozen=True)
class AnnulationRow:
    tag: str
    parcels: list[str]


class AnnulationGateway(ABC):
    @abstractmethod
    def rows(
        self, chat_id: int, on_date: date, tags: Sequence[str]
    ) -> list[AnnulationRow]: ...


class GetAnnulationReport:
    """Аннуляции за дату: лист на тэг, колонка — номера посылок."""

    def __init__(self, gateway: AnnulationGateway, logger: logging.Logger) -> None:
        self._gateway = gateway
        self._logger = logger

    def run(self, params: AnnulationParams) -> TextAnswer | FileAnswer:
        rows = self._gateway.rows(
            chat_id=params.chat_id, on_date=params.on_date, tags=ANNULATION_TAGS
        )
        if not rows:
            self._logger.info('Аннуляций нет за %s', params.on_date)
            return TextAnswer(
                text=lexicon.NOTHING_FOUND_TEXT, flavor=AnswerFlavor.nothing
            )
        content = xlsx.annulations([(row.tag, row.parcels) for row in rows])
        return FileAnswer(
            text=f'Готовлю аннуляции за {params.on_date}',
            flavor=AnswerFlavor.heart,
            file_name=f'annulations_{params.on_date}.xlsx',
            content=content,
        )
