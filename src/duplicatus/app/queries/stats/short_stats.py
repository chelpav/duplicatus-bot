"""Краткая статистика текстом."""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, timedelta
from typing import ClassVar

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor, TextAnswer


@dataclass(frozen=True)
class ShortStatsParams:
    chat_id: int
    tag: str | None = None
    box: int | None = None
    interval_days: int = lexicon.DEFAULT_INTERVAL_DAYS

    MAX_INTERVAL_DAYS: ClassVar[int] = 3650

    def __post_init__(self) -> None:
        if not 0 < self.interval_days <= self.MAX_INTERVAL_DAYS:
            raise ValueError(
                f'период должен быть от 1 до {self.MAX_INTERVAL_DAYS} дней'
            )


@dataclass(frozen=True)
class ShortStatsRow:
    """Строка краткой статы: подпись (номер бокса или тэг) и дата события."""

    label: str | None
    date: date


class ShortStatsGateway(ABC):
    @abstractmethod
    def recent(
        self, chat_id: int, tag: str | None, box: int | None, since: date
    ) -> list[ShortStatsRow]: ...


class GetShortStats:
    """Краткая стата текстом: общее количество и топ-10 последних событий."""

    def __init__(self, gateway: ShortStatsGateway, logger: logging.Logger) -> None:
        self._gateway = gateway
        self._logger = logger

    def run(self, params: ShortStatsParams) -> TextAnswer:
        text = f'Стата за {params.interval_days} дней'
        if params.tag:
            text += f' по тэгу {params.tag}'
        if params.box:
            text += f' по боксу {params.box}'
        if params.tag is None and params.box is None:
            self._logger.info('Краткая стата без тэга и бокса: нечего искать')
            return TextAnswer(
                text=f'{text} ничего не найдено', flavor=AnswerFlavor.nothing
            )
        since = date.today() - timedelta(days=params.interval_days)
        rows = self._gateway.recent(
            chat_id=params.chat_id, tag=params.tag, box=params.box, since=since
        )
        if not rows:
            return TextAnswer(
                text=f'{text} ничего не найдено', flavor=AnswerFlavor.nothing
            )
        lines = [
            f'{row.label} {row.date:%Y-%m-%d}' if row.label else f'{row.date:%Y-%m-%d}'
            for row in rows[:10]
        ]
        text += f'\n общее количество {len(rows)}\n' + '\n'.join(lines)
        return TextAnswer(text=text, flavor=AnswerFlavor.heart)
