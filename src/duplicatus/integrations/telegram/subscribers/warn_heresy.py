"""Подписчик на повтор ереси: предупреждение в чат."""

import logging

from classic.signals import Hub

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor, TextAnswer
from duplicatus.app.commands.messenger import Messenger
from duplicatus.app.commands.signals import HeresyRepeated


class WarnHeresy:
    """Злой стикер и текст предупреждения при повторной ереси."""

    def __init__(self, hub: Hub, messenger: Messenger, logger: logging.Logger) -> None:
        self._messenger = messenger
        self._logger = logger
        hub.add_reaction(HeresyRepeated, self._on_heresy_repeated)

    def _on_heresy_repeated(self, signal: HeresyRepeated) -> None:
        self._logger.info(
            'Ересь повторена: чат %d, бокс %d', signal.chat_id, signal.box
        )
        answer = TextAnswer(
            text=lexicon.heresy_warning(
                box=signal.box,
                tag=signal.tag,
                count=signal.count,
                interval_days=signal.interval_days,
            ),
            flavor=AnswerFlavor.angry,
        )
        self._messenger.send_answer(signal.chat_id, answer)
