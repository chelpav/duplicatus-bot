"""Оркестрация апдейта: ответ на команду бота и запись ереси, если она есть."""

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from duplicatus.app import lexicon
from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.bot_answers import BotAnswers
from duplicatus.app.bot_command import BotCommand, BotCommandParser, CommandKind
from duplicatus.app.commands.messages.save_message import (
    SaveMessage,
    SaveMessageParams,
)
from duplicatus.app.commands.messenger import Messenger
from duplicatus.app.queries.annulation.annulation_report import AnnulationParams
from duplicatus.app.queries.messages.messages_report import MessagesParams
from duplicatus.app.queries.parcels.parcels_report import ParcelsParams
from duplicatus.app.queries.stats.full_stats import FullStatsParams
from duplicatus.app.queries.stats.short_stats import ShortStatsParams
from duplicatus.integrations.telegram.client import (
    TelegramClient,
    TgMessage,
    utf16_span,
)
from duplicatus.integrations.telegram.settings import TelegramSettings

_PLAIN_KINDS = (
    CommandKind.HELP,
    CommandKind.GREET,
    CommandKind.INCORRECT_INTERVAL,
    CommandKind.INCORRECT_DATE,
)


def tag_and_rest(message: TgMessage) -> tuple[str | None, str]:
    """Тэг ереси и текст после него (правила исходного бота, включая pre-хак)."""
    if message.text is None:
        return (None, '')
    text = message.text
    if not message.entities:
        return (None, text)
    entity = message.entities[0]
    if entity.type == 'pre':
        # pre-хак as-is: блок pre, начинающийся с решётки, считается хэштегом
        word = text.split(' ')[0]
        if not word.startswith('#'):
            return (None, text)
        return (word, text[len(word) :])
    if entity.type != 'hashtag':
        return (None, text)
    start, end = utf16_span(text, entity.offset, entity.length)
    return (text[start:end], text[end:])


class HandleUpdate:
    """Апдейт Telegram: ответить на команду бота, записать ересь с тэгом."""

    def __init__(
        self,
        *,
        client: TelegramClient,
        parser: BotCommandParser,
        messenger: Messenger,
        save_message: SaveMessage,
        answers: BotAnswers,
        settings: TelegramSettings,
        logger: logging.Logger,
    ) -> None:
        self._client = client
        self._parser = parser
        self._messenger = messenger
        self._save_message = save_message
        self._answers = answers
        self._settings = settings
        self._logger = logger

    def run(self, payload: object) -> None:
        """Сырой апдейт: вебхук передаёт JSON, long polling — датакласс контракта."""
        update = self._client.parse_update(payload)
        message = update.message or update.edited_message
        if message is None or message.text is None:
            return
        self._logger.info('Апдейт %d: чат %d', update.update_id, message.chat.id)
        sent_at = datetime.fromtimestamp(message.date, ZoneInfo(self._settings.TZ))
        command = self._parser.parse(message.text)
        answer = self._answer(message.chat.id, command)
        if answer is not None:
            self._messenger.send_answer(message.chat.id, answer)
        tag, rest = tag_and_rest(message)
        if tag is None:
            return
        self._save_message.run(
            SaveMessageParams(
                chat_id=message.chat.id,
                message_id=message.message_id,
                tag=tag,
                sent_at=sent_at,
                text_after_tag=rest,
            )
        )

    def _answer(
        self, chat_id: int, command: BotCommand
    ) -> TextAnswer | FileAnswer | None:
        if command.kind is CommandKind.NONE:
            return None
        if command.kind in _PLAIN_KINDS:
            return self._plain_answer(command)
        return self._report_answer(chat_id, command)

    def _plain_answer(self, command: BotCommand) -> TextAnswer:
        if command.kind is CommandKind.HELP:
            return self._answers.get_help.run()
        if command.kind is CommandKind.GREET:
            return self._answers.greet.run()
        if command.kind is CommandKind.INCORRECT_INTERVAL:
            return TextAnswer(
                text=lexicon.INCORRECT_INTERVAL_TEXT, flavor=AnswerFlavor.incorrect
            )
        return TextAnswer(
            text=lexicon.INCORRECT_DATE_TEXT, flavor=AnswerFlavor.incorrect
        )

    def _report_answer(
        self, chat_id: int, command: BotCommand
    ) -> TextAnswer | FileAnswer:
        interval = command.interval_days or lexicon.DEFAULT_INTERVAL_DAYS
        if command.kind is CommandKind.SHORT_STATS:
            return self._answers.short_stats.run(
                ShortStatsParams(
                    chat_id=chat_id,
                    tag=command.tag,
                    box=command.box,
                    interval_days=interval,
                )
            )
        if command.kind is CommandKind.FULL_STATS:
            return self._answers.full_stats.run(
                FullStatsParams(
                    chat_id=chat_id, tag=command.tag, interval_days=interval
                )
            )
        if command.kind is CommandKind.PARCELS:
            return self._answers.parcels_report.run(
                ParcelsParams(chat_id=chat_id, tag=command.tag, interval_days=interval)
            )
        if command.kind is CommandKind.MESSAGES:
            return self._answers.messages_report.run(
                MessagesParams(chat_id=chat_id, tag=command.tag, interval_days=interval)
            )
        if command.kind is CommandKind.ANNULATION and command.on_date is not None:
            return self._answers.annulation_report.run(
                AnnulationParams(chat_id=chat_id, on_date=command.on_date)
            )
        return TextAnswer(
            text=lexicon.INCORRECT_DATE_TEXT, flavor=AnswerFlavor.incorrect
        )
