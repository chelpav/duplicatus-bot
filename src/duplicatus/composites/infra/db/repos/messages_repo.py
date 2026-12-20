"""Инстанс репозитория сообщений."""

from duplicatus.composites.infra.db.engine import engine
from duplicatus.infra.db.repos.messages_repo import PgMessagesRepo

messages_repo = PgMessagesRepo(db=engine)
