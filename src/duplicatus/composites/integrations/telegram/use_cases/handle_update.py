"""Инстанс оркестратора апдейтов."""

import logging

from duplicatus.app.bot_command import BotCommandParser
from duplicatus.composites.app.bot_answers import bot_answers
from duplicatus.composites.app.commands.messages.save_message import save_message
from duplicatus.composites.integrations.telegram.client import client
from duplicatus.composites.integrations.telegram.settings import settings
from duplicatus.integrations.telegram.use_cases.handle_update import HandleUpdate

logger = logging.getLogger(__name__)

handle_update = HandleUpdate(
    client=client,
    parser=BotCommandParser(),
    messenger=client,
    save_message=save_message,
    answers=bot_answers,
    settings=settings,
    logger=logger,
)
