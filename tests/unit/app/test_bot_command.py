"""Юнит-тесты парсера команд (перенос поведения arguments_test.py исходного бота)."""

from datetime import date

from duplicatus.app.bot_command import BotCommandParser, CommandKind


def test_text_without_bot_name_is_not_a_command(
    command_parser: BotCommandParser,
) -> None:
    command = command_parser.parse('хищни фывао жадлоф фвыао')
    assert command.kind is CommandKind.NONE


def test_empty_text_is_not_a_command(command_parser: BotCommandParser) -> None:
    assert command_parser.parse('').kind is CommandKind.NONE


def test_bot_name_without_command_is_short_stats(
    command_parser: BotCommandParser,
) -> None:
    command = command_parser.parse('хищник фывао жадлоф фвыао')
    assert command.kind is CommandKind.SHORT_STATS


def test_full_stats_command(command_parser: BotCommandParser) -> None:
    command = command_parser.parse('хищник стата жадлоф фвыао')
    assert command.kind is CommandKind.FULL_STATS


def test_help_command(command_parser: BotCommandParser) -> None:
    command = command_parser.parse('хищник команды ывао')
    assert command.kind is CommandKind.HELP


def test_greet_command(command_parser: BotCommandParser) -> None:
    command = command_parser.parse('хищник hello ывао')
    assert command.kind is CommandKind.GREET


def test_parcels_command(command_parser: BotCommandParser) -> None:
    command = command_parser.parse('хищник посылки ывао')
    assert command.kind is CommandKind.PARCELS


def test_annulation_with_incorrect_date(command_parser: BotCommandParser) -> None:
    command = command_parser.parse('хищник аннуляция ddsfj')
    assert command.kind is CommandKind.INCORRECT_DATE


def test_annulation_with_correct_date(command_parser: BotCommandParser) -> None:
    command = command_parser.parse('хищник аннуляция 2021-07-08 dfgdfg')
    assert command.kind is CommandKind.ANNULATION
    assert command.on_date == date(2021, 7, 8)


def test_short_interval(command_parser: BotCommandParser) -> None:
    command = command_parser.parse('хищник за 15')
    assert command.kind is CommandKind.SHORT_STATS
    assert command.interval_days == 15


def test_incorrect_interval(command_parser: BotCommandParser) -> None:
    """Регрессия as-is §10.3: раньше ветка падала кортежем вместо Answer."""
    command = command_parser.parse('хищник за месяц')
    assert command.kind is CommandKind.INCORRECT_INTERVAL


def test_box_argument(command_parser: BotCommandParser) -> None:
    command = command_parser.parse('хищник бокс 1243')
    assert command.kind is CommandKind.SHORT_STATS
    assert command.box == 1243


def test_parcels_with_tag_and_interval(command_parser: BotCommandParser) -> None:
    command = command_parser.parse('хищник посылки за 43 тэг негабарит')
    assert command.kind is CommandKind.PARCELS
    assert command.tag == 'негабарит'
    assert command.interval_days == 43


def test_messages_with_tag_and_interval(command_parser: BotCommandParser) -> None:
    command = command_parser.parse('хищник инв тэг инвентаризация за 36')
    assert command.kind is CommandKind.MESSAGES
    assert command.tag == 'инвентаризация'
    assert command.interval_days == 36


def test_last_command_token_wins(command_parser: BotCommandParser) -> None:
    command = command_parser.parse('хищник посылки команды')
    assert command.kind is CommandKind.HELP


def test_box_argument_without_digits_is_ignored(
    command_parser: BotCommandParser,
) -> None:
    command = command_parser.parse('хищник бокс abc')
    assert command.kind is CommandKind.SHORT_STATS
    assert command.box is None
