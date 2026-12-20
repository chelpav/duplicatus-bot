"""Инстанс гейтвея текстов сообщений."""

from duplicatus.composites.infra.db.engine import engine
from duplicatus.infra.db.gateways.messages import PgMessagesGateway

pg_messages_gateway = PgMessagesGateway(db=engine)
