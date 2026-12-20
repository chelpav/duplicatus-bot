"""Запись сообщения-ереси с проверкой повторов."""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from classic.signals import Hub

from duplicatus.app import lexicon
from duplicatus.app.commands.signals import HeresyRepeated
from duplicatus.app.domain.message import WARNING_EXEMPT_TAGS, Message, MessagesRepo


@dataclass(frozen=True)
class SaveMessageParams:
    chat_id: int
    message_id: int
    tag: str
    sent_at: datetime
    text_after_tag: str

    def __post_init__(self) -> None:
        if not self.tag:
            raise ValueError('тэг не может быть пустым')
        if self.message_id <= 0:
            raise ValueError('message_id должен быть положительным')


class SaveMessage:
    """Записать сообщение-ересь; при повторе на постомате — сигнал HeresyRepeated.

    Повтор — тот же тэг на том же постомате того же чата за период по умолчанию;
    тэги-исключения и аннуляционные тэги предупреждением не сопровождаются.
    """

    def __init__(
        self, messages: MessagesRepo, hub: Hub, logger: logging.Logger
    ) -> None:
        self._messages = messages
        self._hub = hub
        self._logger = logger

    def run(self, params: SaveMessageParams) -> None:
        message = Message.parse(
            chat_id=params.chat_id,
            message_id=params.message_id,
            tag=params.tag,
            sent_at=params.sent_at,
            text_after_tag=params.text_after_tag,
        )
        self._messages.save(message)
        since = message.date - timedelta(days=lexicon.DEFAULT_INTERVAL_DAYS)
        repeats = self._messages.find(
            Message.heresy_repeat(
                chat_id=message.chat_id,
                tag=message.tag,
                box=message.box,
                since=since,
            )
        )
        self._logger.info(
            'Записана ересь %s: постомат %s, посылок %d, повторов за период %d',
            message.tag,
            message.box,
            len(message.parcels),
            len(repeats),
        )
        if message.box is None or len(repeats) <= 1:
            return
        if message.tag in WARNING_EXEMPT_TAGS or message.is_annulation():
            return
        self._hub.notify(
            HeresyRepeated(
                chat_id=message.chat_id,
                box=message.box,
                tag=message.tag,
                count=len(repeats),
                interval_days=lexicon.DEFAULT_INTERVAL_DAYS,
            )
        )
