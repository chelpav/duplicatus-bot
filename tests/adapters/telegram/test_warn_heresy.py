"""Тесты подписчика предупреждения о повторной ереси."""

import logging
from dataclasses import dataclass

import pytest
from classic.signals import Hub

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.commands.messenger import Messenger
from duplicatus.app.commands.signals import HeresyRepeated
from duplicatus.integrations.telegram.subscribers.warn_heresy import WarnHeresy

CHAT_ID = -1001323526082


@dataclass
class SentAnswer:
    chat_id: int
    answer: TextAnswer | FileAnswer


class FakeMessenger(Messenger):
    def __init__(self) -> None:
        self.answers: list[SentAnswer] = []

    def send_answer(self, chat_id: int, answer: TextAnswer | FileAnswer) -> None:
        self.answers.append(SentAnswer(chat_id=chat_id, answer=answer))


@pytest.fixture
def fake_messenger() -> FakeMessenger:
    return FakeMessenger()


def test_heresy_repeated_sends_warning(
    hub: Hub, fake_messenger: FakeMessenger, logger: logging.Logger
) -> None:
    WarnHeresy(hub=hub, messenger=fake_messenger, logger=logger)
    hub.notify(
        HeresyRepeated(
            chat_id=CHAT_ID, box=9854, tag='#ересь', count=2, interval_days=60
        )
    )
    [sent] = fake_messenger.answers
    assert sent.answer == TextAnswer(
        text=lexicon.heresy_warning(box=9854, tag='#ересь', count=2, interval_days=60),
        flavor=AnswerFlavor.angry,
    )
