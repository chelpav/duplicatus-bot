"""Репозиторий сообщений на Postgres: classic-db-tools + psycopg 3."""

from classic.criteria import Criteria
from classic.db_tools import Entity

from duplicatus.app.domain.message import Message, MessagesRepo
from duplicatus.infra.db.constants import DbEngine


class PgMessagesRepo(MessagesRepo):
    """Идемпотентная запись по (chat_id, message_id) и поиск по критериям."""

    def __init__(self, db: DbEngine) -> None:
        self._db = db

    def save(self, message: Message) -> Message:
        message.check()
        inner_id = self._db.query_from('aggregates/messages/save.sql').scalar(
            chat_id=message.chat_id,
            message_id=message.message_id,
            tag=message.tag,
            box=message.box,
            text=message.text,
            sent_at=message.sent_at,
            date=message.date,
            parcels=message.parcels,
        )
        message.inner_id = inner_id
        return message

    def find(self, criteria: Criteria[Message]) -> list[Message]:
        return (
            self._db.query_from('aggregates/messages/find.sql.tmpl')
            .map_to(Message, Message=Entity(Message, 'inner_id'))
            .all(criteria=criteria)
        )
