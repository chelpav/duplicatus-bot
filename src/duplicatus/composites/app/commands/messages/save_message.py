"""Инстанс команды записи сообщения: граница транзакции — run."""

import logging

from duplicatus.app.commands.messages.save_message import SaveMessage
from duplicatus.composites.app.hub import hub
from duplicatus.composites.infra.db.engine import engine
from duplicatus.composites.infra.db.repos.messages_repo import messages_repo

logger = logging.getLogger(__name__)

save_message = SaveMessage(messages=messages_repo, hub=hub, logger=logger)
save_message.run = engine.transaction(save_message.run)  # pyright: ignore[reportAttributeAccessIssue]  # транзакция навешивается в композите — паттерн скилла
