"""Юнит-тесты справки бота."""

from duplicatus.app.answers import AnswerFlavor
from duplicatus.app.queries.help import GetBotHelp


def test_help_mentions_all_commands() -> None:
    answer = GetBotHelp().run()
    assert answer.flavor is AnswerFlavor.greetings
    for word in ('хищник', 'стату', 'посылки', 'аннуляция', 'сообщения', 'бокс'):
        assert word in answer.text
