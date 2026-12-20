"""Отчёт с полным текстом сообщений по тэгу, файлом xlsx."""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, timedelta
from typing import ClassVar

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.reports import xlsx


@dataclass(frozen=True)
class MessagesParams:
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
class MessagesRow:
    date: date
    box: int | None
    text: str


class MessagesGateway(ABC):
    @abstractmethod
    def rows(self, chat_id: int, tag: str, since: date) -> list[MessagesRow]: ...


class GetMessagesReport:
    """Сообщения по тэгу (по умолчанию #инвентаризация): дата, бокс, текст."""

    def __init__(self, gateway: MessagesGateway, logger: logging.Logger) -> None:
        self._gateway = gateway
        self._logger = logger

    def run(self, params: MessagesParams) -> TextAnswer | FileAnswer:
        tag = f'#{params.tag}' if params.tag else '#инвентаризация'
        since = date.today() - timedelta(days=params.interval_days)
        rows = self._gateway.rows(chat_id=params.chat_id, tag=tag, since=since)
        if not rows:
            self._logger.info(
                'Сообщений по %s нет за %s дней', tag, params.interval_days
            )
            return TextAnswer(
                text=lexicon.NOTHING_FOUND_TEXT, flavor=AnswerFlavor.nothing
            )
        content = xlsx.messages(
            [(row.date, row.box, row.text) for row in rows], tag=tag
        )
        return FileAnswer(
            text=f'Готовлю отчет по сообщениям за {params.interval_days} по тэгу {tag}',
            flavor=AnswerFlavor.heart,
            file_name='messages.xlsx',
            content=content,
        )
