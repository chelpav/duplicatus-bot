"""Приветствие бота."""

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor, TextAnswer


class Greet:
    """Ответ на приветствие."""

    def run(self) -> TextAnswer:
        return TextAnswer(text=lexicon.GREETINGS_TEXT, flavor=AnswerFlavor.greetings)
