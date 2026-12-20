"""Тесты оркестратора апдейта: команды бота и запись ересей (фейки app)."""

import logging
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from duplicatus.app.answers import AnswerFlavor, FileAnswer, TextAnswer
from duplicatus.app.bot_answers import BotAnswers
from duplicatus.app.bot_command import BotCommandParser
from duplicatus.app.commands.messages.save_message import (
    SaveMessage,
    SaveMessageParams,
)
from duplicatus.app.commands.messenger import Messenger
from duplicatus.app.queries.annulation.annulation_report import (
    AnnulationParams,
    GetAnnulationReport,
)
from duplicatus.app.queries.greet import Greet
from duplicatus.app.queries.help import GetBotHelp
from duplicatus.app.queries.messages.messages_report import (
    GetMessagesReport,
    MessagesParams,
)
from duplicatus.app.queries.parcels.parcels_report import (
    GetParcelsReport,
    ParcelsParams,
)
from duplicatus.app.queries.stats.full_stats import FullStatsParams, GetFullStats
from duplicatus.app.queries.stats.short_stats import GetShortStats, ShortStatsParams
from duplicatus.integrations.telegram.client import TelegramClient
from duplicatus.integrations.telegram.settings import TelegramSettings
from duplicatus.integrations.telegram.use_cases.handle_update import HandleUpdate

CHAT_ID = -1001323526082
DATE = 1760000000
SENT_AT = datetime.fromtimestamp(DATE, ZoneInfo('Europe/Moscow'))


@dataclass
class SentAnswer:
    chat_id: int
    answer: TextAnswer | FileAnswer


class FakeMessenger(Messenger):
    def __init__(self) -> None:
        self.answers: list[SentAnswer] = []

    def send_answer(self, chat_id: int, answer: TextAnswer | FileAnswer) -> None:
        self.answers.append(SentAnswer(chat_id=chat_id, answer=answer))


class FakeSaveMessage(SaveMessage):
    def __init__(self) -> None:
        self.params: list[SaveMessageParams] = []

    def run(self, params: SaveMessageParams) -> None:
        self.params.append(params)


class FakeGetBotHelp(GetBotHelp):
    def __init__(self) -> None:
        pass

    def run(self) -> TextAnswer:
        return TextAnswer(text='справка', flavor=AnswerFlavor.greetings)


class FakeGreet(Greet):
    def __init__(self) -> None:
        pass

    def run(self) -> TextAnswer:
        return TextAnswer(text='приветствие', flavor=AnswerFlavor.greetings)


class FakeGetShortStats(GetShortStats):
    def __init__(self) -> None:
        pass

    def run(self, params: ShortStatsParams) -> TextAnswer:
        return TextAnswer(text=f'стата по {params.tag}', flavor=AnswerFlavor.heart)


class FakeGetFullStats(GetFullStats):
    def __init__(self) -> None:
        pass

    def run(self, params: FullStatsParams) -> FileAnswer:
        return FileAnswer(
            text='полная стата',
            flavor=AnswerFlavor.wow,
            file_name='stats.xlsx',
            content=b'stats',
        )


class FakeGetParcelsReport(GetParcelsReport):
    def __init__(self) -> None:
        pass

    def run(self, params: ParcelsParams) -> FileAnswer:
        return FileAnswer(
            text='посылки',
            flavor=AnswerFlavor.heart,
            file_name='parcels.xlsx',
            content=b'parcels',
        )


class FakeGetMessagesReport(GetMessagesReport):
    def __init__(self) -> None:
        pass

    def run(self, params: MessagesParams) -> FileAnswer:
        return FileAnswer(
            text='сообщения',
            flavor=AnswerFlavor.heart,
            file_name='messages.xlsx',
            content=b'messages',
        )


class FakeGetAnnulationReport(GetAnnulationReport):
    def __init__(self) -> None:
        pass

    def run(self, params: AnnulationParams) -> FileAnswer:
        return FileAnswer(
            text='аннуляции',
            flavor=AnswerFlavor.heart,
            file_name='annulations.xlsx',
            content=b'annulations',
        )


def update_payload(
    text: str | None,
    *,
    entities: list[dict[str, object]] | None = None,
    edited: bool = False,
) -> dict[str, object]:
    message: dict[str, object] = {
        'message_id': 1,
        'date': DATE,
        'chat': {'id': CHAT_ID},
    }
    if text is not None:
        message['text'] = text
    if entities is not None:
        message['entities'] = entities
    return {
        'update_id': 100,
        'edited_message' if edited else 'message': message,
    }


@pytest.fixture
def fake_messenger() -> FakeMessenger:
    return FakeMessenger()


@pytest.fixture
def fake_save_message() -> FakeSaveMessage:
    return FakeSaveMessage()


@pytest.fixture
def bot_answers() -> BotAnswers:
    return BotAnswers(
        get_help=FakeGetBotHelp(),
        greet=FakeGreet(),
        short_stats=FakeGetShortStats(),
        full_stats=FakeGetFullStats(),
        parcels_report=FakeGetParcelsReport(),
        messages_report=FakeGetMessagesReport(),
        annulation_report=FakeGetAnnulationReport(),
    )


@pytest.fixture
def handle_update(
    fake_messenger: FakeMessenger,
    fake_save_message: FakeSaveMessage,
    bot_answers: BotAnswers,
    logger: logging.Logger,
) -> HandleUpdate:
    settings = TelegramSettings(BOT_TOKEN='token')
    client = TelegramClient(settings=settings, logger=logger)
    return HandleUpdate(
        client=client,
        parser=BotCommandParser(),
        messenger=fake_messenger,
        save_message=fake_save_message,
        answers=bot_answers,
        settings=settings,
        logger=logger,
    )


def test_greet_command_answered(
    handle_update: HandleUpdate,
    fake_messenger: FakeMessenger,
    fake_save_message: FakeSaveMessage,
) -> None:
    handle_update.run(update_payload('хищник hello', entities=[]))
    assert fake_messenger.answers == [
        SentAnswer(
            chat_id=CHAT_ID,
            answer=TextAnswer(text='приветствие', flavor=AnswerFlavor.greetings),
        )
    ]
    assert fake_save_message.params == []


def test_incorrect_interval_answered(
    handle_update: HandleUpdate, fake_messenger: FakeMessenger
) -> None:
    handle_update.run(update_payload('хищник за месяц', entities=[]))
    [sent] = fake_messenger.answers
    assert sent.answer.text == 'Задай корректный период в днях'
    assert sent.answer.flavor is AnswerFlavor.incorrect


def test_heresy_saved_without_answer(
    handle_update: HandleUpdate,
    fake_messenger: FakeMessenger,
    fake_save_message: FakeSaveMessage,
) -> None:
    payload = update_payload(
        '#ересь 9854 тайник',
        entities=[{'type': 'hashtag', 'offset': 0, 'length': 6}],
    )
    handle_update.run(payload)
    [params] = fake_save_message.params
    assert params.chat_id == CHAT_ID
    assert params.message_id == 1
    assert params.tag == '#ересь'
    assert params.text_after_tag == ' 9854 тайник'
    assert params.sent_at == SENT_AT
    assert fake_messenger.answers == []


def test_edited_heresy_saved(
    handle_update: HandleUpdate, fake_save_message: FakeSaveMessage
) -> None:
    payload = update_payload(
        '#ересь 9854 тайник',
        entities=[{'type': 'hashtag', 'offset': 0, 'length': 6}],
        edited=True,
    )
    handle_update.run(payload)
    [params] = fake_save_message.params
    assert params.tag == '#ересь'


def test_emoji_before_hashtag_is_counted(
    handle_update: HandleUpdate, fake_save_message: FakeSaveMessage
) -> None:
    """Регрессия as-is §10.5: смещения Telegram в UTF-16, у Python — code points."""
    payload = update_payload(
        '😀 #ересь тайник',
        entities=[{'type': 'hashtag', 'offset': 3, 'length': 6}],
    )
    handle_update.run(payload)
    [params] = fake_save_message.params
    assert params.tag == '#ересь'
    assert params.text_after_tag == ' тайник'


def test_pre_hacked_message_tag(
    handle_update: HandleUpdate, fake_save_message: FakeSaveMessage
) -> None:
    payload = update_payload(
        '#испорчен 9854 блок pre',
        entities=[{'type': 'pre', 'offset': 0, 'length': 30}],
    )
    handle_update.run(payload)
    [params] = fake_save_message.params
    assert params.tag == '#испорчен'
    assert params.text_after_tag == ' 9854 блок pre'


def test_full_stats_file_is_sent(
    handle_update: HandleUpdate,
    fake_messenger: FakeMessenger,
    fake_save_message: FakeSaveMessage,
) -> None:
    handle_update.run(update_payload('хищник стата за 30', entities=[]))
    [sent] = fake_messenger.answers
    assert sent.answer == FileAnswer(
        text='полная стата',
        flavor=AnswerFlavor.wow,
        file_name='stats.xlsx',
        content=b'stats',
    )
    assert fake_save_message.params == []


def test_annulation_dispatches_report(
    handle_update: HandleUpdate, fake_messenger: FakeMessenger
) -> None:
    handle_update.run(update_payload('хищник аннуляция 2026-12-20', entities=[]))
    [sent] = fake_messenger.answers
    assert isinstance(sent.answer, FileAnswer)
    assert sent.answer.file_name == 'annulations.xlsx'


def test_update_without_text_is_ignored(
    handle_update: HandleUpdate,
    fake_messenger: FakeMessenger,
    fake_save_message: FakeSaveMessage,
) -> None:
    handle_update.run(update_payload(None))
    assert fake_messenger.answers == []
    assert fake_save_message.params == []


def test_heresy_and_command_in_one_message(
    handle_update: HandleUpdate,
    fake_messenger: FakeMessenger,
    fake_save_message: FakeSaveMessage,
) -> None:
    """Сообщение боту с хэштегом: и ответ на команду, и запись ереси (as-is)."""
    payload = update_payload(
        'хищник hello #ересь 9854 тайник',
        entities=[{'type': 'hashtag', 'offset': 13, 'length': 6}],
    )
    handle_update.run(payload)
    assert len(fake_messenger.answers) == 1
    [params] = fake_save_message.params
    assert params.tag == '#ересь'
