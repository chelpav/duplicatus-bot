"""Инстанс ежедневного напоминания."""

import logging

from duplicatus.app.commands.daily.send_everyday_message import SendEverydayMessage
from duplicatus.composites.integrations.telegram.client import client

logger = logging.getLogger(__name__)

send_everyday_message = SendEverydayMessage(messenger=client, logger=logger)
