"""Ежедневное напоминание в чат (задача планировщика)."""

import logging
from dataclasses import dataclass

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor, TextAnswer
from duplicatus.app.commands.messenger import Messenger


@dataclass(frozen=True)
class SendEverydayMessageParams:
    chat_id: int


class SendEverydayMessage:
    """Текст напоминания без стикера (текст исходного everyday_message.py)."""

    def __init__(self, messenger: Messenger, logger: logging.Logger) -> None:
        self._messenger = messenger
        self._logger = logger

    def run(self, params: SendEverydayMessageParams) -> None:
        self._logger.info('Ежедневное напоминание: чат %d', params.chat_id)
        self._messenger.send_answer(
            params.chat_id,
            TextAnswer(text=lexicon.EVERYDAY_TEXT, flavor=AnswerFlavor.plain),
        )
