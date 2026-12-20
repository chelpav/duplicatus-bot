"""Общие фикстуры unit-тестов app: хаб сигналов, логгер, парсер команд."""

import logging

import pytest
from classic.signals import Hub

from duplicatus.app.bot_command import BotCommandParser
from duplicatus.app.commands.signals import HeresyRepeated


@pytest.fixture
def command_parser() -> BotCommandParser:
    return BotCommandParser()


@pytest.fixture
def hub() -> Hub:
    return Hub()


@pytest.fixture
def heresy_signals(hub: Hub) -> list[HeresyRepeated]:
    signals: list[HeresyRepeated] = []
    hub.add_reaction(HeresyRepeated, signals.append)
    return signals


@pytest.fixture
def logger() -> logging.Logger:
    return logging.getLogger('duplicatus.tests')
