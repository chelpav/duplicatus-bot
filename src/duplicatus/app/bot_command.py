"""Разбор текста сообщения в команду бота (поведение парсера исходного бота)."""

from dataclasses import dataclass
from datetime import date
from enum import Enum

from duplicatus.app import lexicon


class CommandKind(Enum):
    """Действия бота; NONE — сообщение боту не адресовано."""

    NONE = 'none'
    HELP = 'help'
    GREET = 'greet'
    SHORT_STATS = 'short_stats'
    FULL_STATS = 'full_stats'
    PARCELS = 'parcels'
    MESSAGES = 'messages'
    ANNULATION = 'annulation'
    INCORRECT_INTERVAL = 'incorrect_interval'
    INCORRECT_DATE = 'incorrect_date'


@dataclass(frozen=True)
class BotCommand:
    kind: CommandKind
    tag: str | None = None
    box: int | None = None
    interval_days: int | None = None
    on_date: date | None = None


_COMMANDS: dict[str, CommandKind] = {
    alias: kind
    for kind, aliases in (
        (CommandKind.HELP, lexicon.HELP_ALIASES),
        (CommandKind.GREET, lexicon.GREET_ALIASES),
        (CommandKind.FULL_STATS, lexicon.FULL_STATS_ALIASES),
        (CommandKind.PARCELS, lexicon.PARCELS_ALIASES),
        (CommandKind.MESSAGES, lexicon.MESSAGES_ALIASES),
        (CommandKind.ANNULATION, lexicon.ANNULATION_ALIASES),
    )
    for alias in aliases
}


@dataclass
class _CommandArgs:
    """Аргументы команды, накопленные по ходу разбора токенов."""

    tag: str | None = None
    box: int | None = None
    interval_days: int | None = None
    on_date: date | None = None


def _command_kind(tokens: list[str]) -> BotCommand:
    """Имя без команды — краткая стата; последний совпавший токен побеждает."""
    kind = CommandKind.SHORT_STATS
    for token in tokens[1:]:
        kind = _COMMANDS.get(token, kind)
    return BotCommand(kind=kind)


def _parse_args(tokens: list[str]) -> _CommandArgs | BotCommand:
    """Аргумент действует, только если за ним есть значение (as-is).

    Некорректный период или дата прерывают разбор ответом-подсказкой.
    """
    args = _CommandArgs()
    for idx, token in enumerate(tokens[1:], start=1):
        if len(tokens) <= idx + 1:
            continue
        value = tokens[idx + 1]
        if token in lexicon.TAG_ARG_ALIASES:
            args.tag = value
        elif token in lexicon.BOX_ARG_ALIASES:
            args.box = int(value) if value.isdigit() else None
        elif token in lexicon.INTERVAL_ARG_ALIASES:
            try:
                args.interval_days = int(value)
            except ValueError:
                return BotCommand(kind=CommandKind.INCORRECT_INTERVAL)
        elif token in lexicon.ANNULATION_ALIASES:
            try:
                args.on_date = date.fromisoformat(value)
            except ValueError:
                return BotCommand(kind=CommandKind.INCORRECT_DATE)
    return args


class BotCommandParser:
    """Разбирает текст: имя бота, команда и аргументы (тэг, бокс, период, дата)."""

    def parse(self, text: str) -> BotCommand:
        tokens = text.lower().lstrip().split()
        if not tokens or tokens[0] not in lexicon.BOT_NAMES:
            return BotCommand(kind=CommandKind.NONE)
        command = _command_kind(tokens)
        args = _parse_args(tokens)
        if isinstance(args, BotCommand):
            return args
        if command.kind is CommandKind.ANNULATION and args.on_date is None:
            return BotCommand(kind=CommandKind.INCORRECT_DATE)
        return BotCommand(
            kind=command.kind,
            tag=args.tag,
            box=args.box,
            interval_days=args.interval_days,
            on_date=args.on_date,
        )
