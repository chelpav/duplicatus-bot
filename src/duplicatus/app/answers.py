"""Общие DTO ответов бота для всех запросов приложения."""

from dataclasses import dataclass
from enum import Enum


class AnswerFlavor(Enum):
    """Оттенок ответа: интеграция переводит его в стикер мессенджера.

    `plain` — без стикера, просто сообщение (ежедневные напоминания).
    """

    greetings = 'greetings'
    wow = 'wow'
    heart = 'heart'
    nothing = 'nothing'
    incorrect = 'incorrect'
    angry = 'angry'
    plain = 'plain'


@dataclass(frozen=True)
class TextAnswer:
    text: str
    flavor: AnswerFlavor


@dataclass(frozen=True)
class FileAnswer:
    text: str
    flavor: AnswerFlavor
    file_name: str
    content: bytes
