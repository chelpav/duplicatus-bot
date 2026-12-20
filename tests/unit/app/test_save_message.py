"""Юнит-тесты команды SaveMessage: запись и предупреждение о повторе ереси."""

import logging
from datetime import UTC, date, datetime

import pytest
from classic.signals import Hub

from duplicatus.app.commands.messages.save_message import (
    SaveMessage,
    SaveMessageParams,
)
from duplicatus.app.commands.signals import HeresyRepeated
from duplicatus.app.domain.message import Message, MessagesRepo

CHAT_ID = -1001323526082


def make_params(
    message_id: int,
    *,
    tag: str = '#ересь',
    text: str = ' 9854 тайник',
    day: date = date(2026, 12, 20),
) -> SaveMessageParams:
    """Фабрика параметров записи: дефолты и точечные переопределения."""
    return SaveMessageParams(
        chat_id=CHAT_ID,
        message_id=message_id,
        tag=tag,
        sent_at=datetime(day.year, day.month, day.day, 12, 0, tzinfo=UTC),
        text_after_tag=text,
    )


def _saved_heresy(messages_repo: MessagesRepo, tag: str, box: int) -> list[Message]:
    return messages_repo.find(
        Message.heresy_repeat(chat_id=CHAT_ID, tag=tag, box=box, since=date(2026, 1, 1))
    )


def test_first_heresy_is_saved_without_warning(
    messages_repo: MessagesRepo,
    hub: Hub,
    heresy_signals: list[HeresyRepeated],
    logger: logging.Logger,
) -> None:
    save_message = SaveMessage(messages=messages_repo, hub=hub, logger=logger)
    save_message.run(make_params(message_id=1))
    assert len(_saved_heresy(messages_repo, '#ересь', 9854)) == 1
    assert heresy_signals == []


def test_repeated_heresy_signals_warning(
    messages_repo: MessagesRepo,
    hub: Hub,
    heresy_signals: list[HeresyRepeated],
    logger: logging.Logger,
) -> None:
    save_message = SaveMessage(messages=messages_repo, hub=hub, logger=logger)
    save_message.run(make_params(message_id=1))
    save_message.run(make_params(message_id=2))
    assert len(heresy_signals) == 1
    signal = heresy_signals[0]
    assert signal.chat_id == CHAT_ID
    assert signal.box == 9854
    assert signal.tag == '#ересь'
    assert signal.count == 2
    assert signal.interval_days == 60


def test_exempt_tag_never_signals(
    messages_repo: MessagesRepo,
    hub: Hub,
    heresy_signals: list[HeresyRepeated],
    logger: logging.Logger,
) -> None:
    save_message = SaveMessage(messages=messages_repo, hub=hub, logger=logger)
    save_message.run(make_params(message_id=1, tag='#инвентаризация'))
    save_message.run(make_params(message_id=2, tag='#инвентаризация'))
    assert heresy_signals == []


def test_annulation_tag_never_signals(
    messages_repo: MessagesRepo,
    hub: Hub,
    heresy_signals: list[HeresyRepeated],
    logger: logging.Logger,
) -> None:
    save_message = SaveMessage(messages=messages_repo, hub=hub, logger=logger)
    save_message.run(make_params(message_id=1, tag='#испорчен'))
    save_message.run(make_params(message_id=2, tag='#испорчен'))
    assert heresy_signals == []


def test_different_box_does_not_signal(
    messages_repo: MessagesRepo,
    hub: Hub,
    heresy_signals: list[HeresyRepeated],
    logger: logging.Logger,
) -> None:
    save_message = SaveMessage(messages=messages_repo, hub=hub, logger=logger)
    save_message.run(make_params(message_id=1, text=' 9854 тайник'))
    save_message.run(make_params(message_id=2, text=' 1111 другой тайник'))
    assert heresy_signals == []


def test_old_heresy_outside_interval_does_not_signal(
    messages_repo: MessagesRepo,
    hub: Hub,
    heresy_signals: list[HeresyRepeated],
    logger: logging.Logger,
) -> None:
    save_message = SaveMessage(messages=messages_repo, hub=hub, logger=logger)
    save_message.run(make_params(message_id=1, day=date(2026, 10, 1)))
    save_message.run(make_params(message_id=2, day=date(2026, 12, 20)))
    assert heresy_signals == []


def test_edit_of_same_message_keeps_single_row(
    messages_repo: MessagesRepo,
    hub: Hub,
    heresy_signals: list[HeresyRepeated],
    logger: logging.Logger,
) -> None:
    save_message = SaveMessage(messages=messages_repo, hub=hub, logger=logger)
    save_message.run(make_params(message_id=1, text=' 9854 тайник'))
    save_message.run(make_params(message_id=1, text=' 9854 уточнённый тайник'))
    assert len(_saved_heresy(messages_repo, '#ересь', 9854)) == 1
    assert heresy_signals == []


def test_params_reject_empty_tag() -> None:
    with pytest.raises(ValueError, match='тэг'):
        SaveMessageParams(
            chat_id=CHAT_ID,
            message_id=1,
            tag='',
            sent_at=datetime(2026, 12, 20, 12, 0, tzinfo=UTC),
            text_after_tag=' 9854',
        )


def test_params_reject_nonpositive_message_id() -> None:
    with pytest.raises(ValueError, match='message_id'):
        SaveMessageParams(
            chat_id=CHAT_ID,
            message_id=0,
            tag='#ересь',
            sent_at=datetime(2026, 12, 20, 12, 0, tzinfo=UTC),
            text_after_tag=' 9854',
        )
