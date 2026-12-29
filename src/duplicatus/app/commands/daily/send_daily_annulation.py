"""Ежедневный отчёт аннуляций в чат (задача планировщика)."""

import logging
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.commands.messenger import Messenger
from duplicatus.app.reports import xlsx

# Копия набора тэгов-аннуляций: CQRS — команды не импортируют запросы.
ANNULATION_TAGS: tuple[str, ...] = (
    '#испорчен',
    '#негабарит',
    '#демонтирован',
    '#физдубль',
    '#витрина',
)


@dataclass(frozen=True)
class SendDailyAnnulationParams:
    chat_id: int


@dataclass(frozen=True)
class DailyAnnulationRow:
    tag: str
    parcels: list[str]


class DailyAnnulationsGateway(ABC):
    @abstractmethod
    def rows(
        self, chat_id: int, on_date: date, tags: Sequence[str]
    ) -> list[DailyAnnulationRow]: ...


class SendDailyAnnulation:
    """Аннуляции за закрывшийся день файлом xlsx в чат; пустой день — сообщение."""

    def __init__(
        self,
        gateway: DailyAnnulationsGateway,
        messenger: Messenger,
        logger: logging.Logger,
        tz: ZoneInfo,
    ) -> None:
        self._gateway = gateway
        self._messenger = messenger
        self._logger = logger
        self._tz = tz

    def run(self, params: SendDailyAnnulationParams) -> None:
        # день отчёта — в таймзоне сообщений, а не сервера: граница 16:00
        # должна совпадать на любой машине
        on_date = datetime.now(self._tz).date()
        rows = self._gateway.rows(
            chat_id=params.chat_id, on_date=on_date, tags=ANNULATION_TAGS
        )
        if not rows:
            self._logger.info('Аннуляций за %s нет', on_date)
            self._messenger.send_answer(
                params.chat_id,
                TextAnswer(
                    text=f'annulations_{on_date} is empty',
                    flavor=AnswerFlavor.plain,
                ),
            )
            return
        content = xlsx.annulations([(row.tag, row.parcels) for row in rows])
        self._messenger.send_answer(
            params.chat_id,
            FileAnswer(
                text=f'Готовлю аннуляцию за {on_date}',
                flavor=AnswerFlavor.heart,
                file_name=f'annulations_{on_date}.xlsx',
                content=content,
            ),
        )
