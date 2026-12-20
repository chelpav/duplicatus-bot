"""Юнит-тесты приветствия бота."""

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor
from duplicatus.app.queries.greet import Greet


def test_greet_text() -> None:
    answer = Greet().run()
    assert answer.text == lexicon.GREETINGS_TEXT
    assert answer.flavor is AnswerFlavor.greetings
