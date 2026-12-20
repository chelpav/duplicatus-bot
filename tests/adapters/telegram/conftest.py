"""Общие фикстуры тестов интеграции Telegram."""

import logging

import pytest
from classic.signals import Hub


@pytest.fixture
def hub() -> Hub:
    return Hub()


@pytest.fixture
def logger() -> logging.Logger:
    return logging.getLogger('duplicatus.tests.telegram')
