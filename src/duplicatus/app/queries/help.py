"""Справка по командам бота."""

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor, TextAnswer


class GetBotHelp:
    """Текст-справка со всеми командами бота."""

    def run(self) -> TextAnswer:
        return TextAnswer(text=lexicon.HELP_TEXT, flavor=AnswerFlavor.greetings)
