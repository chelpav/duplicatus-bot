"""ABC мессенджера: отправка готовых ответов бота наружу."""

from abc import ABC, abstractmethod

from duplicatus.app.answers import FileAnswer, TextAnswer


class Messenger(ABC):
    """Мессенджер бота: доставить ответ (текст, стикер, файл) в чат.

    Стикер выбирается по оттенку ответа; маппинг оттенков на стикеры
    принадлежит интеграции.
    """

    @abstractmethod
    def send_answer(self, chat_id: int, answer: TextAnswer | FileAnswer) -> None: ...
