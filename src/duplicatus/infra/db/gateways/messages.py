"""Гейтвей текстов сообщений по тэгу за период."""

from datetime import date

from classic.db_tools import Value

from duplicatus.app.queries.messages.messages_report import (
    MessagesGateway,
    MessagesRow,
)
from duplicatus.infra.db.constants import DbEngine


class PgMessagesGateway(MessagesGateway):
    def __init__(self, db: DbEngine) -> None:
        self._db = db

    def rows(self, chat_id: int, tag: str, since: date) -> list[MessagesRow]:
        return (
            self._db.query_from('gateways/messages.sql')
            .map_to(MessagesRow, MessagesRow=Value(MessagesRow))
            .all(chat_id=chat_id, tag=tag, since=since)
        )
