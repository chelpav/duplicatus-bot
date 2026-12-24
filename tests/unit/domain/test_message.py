"""Юнит-тесты агрегата Message: правила распознавания и критерий повтора."""

from datetime import UTC, date, datetime

import pytest

from duplicatus.app.domain.errors import DomainError
from duplicatus.app.domain.message import (
    HeresyTagMalformed,
    Message,
    MessageTextTooLong,
    extract_box,
)

CHAT_ID = -1001323526082


def make_message(
    *,
    tag: str = '#ересь',
    box: int | None = 9854,
    text: str = ' тайник',
) -> Message:
    """Фабрика агрегата с дефолтами; переопределяется точечно."""
    return Message(
        chat_id=CHAT_ID,
        message_id=1,
        tag=tag,
        sent_at=datetime(2026, 12, 20, 12, 0, tzinfo=UTC),
        box=box,
        text=text,
        parcels=['12345678-1234-56'],
        date=date(2026, 12, 20),
    )


def test_parse_extracts_box_text_and_parcels() -> None:
    message = Message.parse(
        chat_id=CHAT_ID,
        message_id=42,
        tag='#Восстание',
        sent_at=datetime(2026, 12, 20, 12, 0, tzinfo=UTC),
        text_after_tag=' 9854 повстанец спрятал 12345678-1234-56 в тайнике',
    )
    assert message.tag == '#восстание'
    assert message.box == 9854
    assert message.text == ' повстанец спрятал 12345678-1234-56 в тайнике'
    assert message.parcels == ['12345678-1234-56']
    assert message.date == date(2026, 12, 20)


def test_parse_truncates_long_tag() -> None:
    long_tag = '#а' * 60
    message = Message.parse(
        chat_id=CHAT_ID,
        message_id=1,
        tag=long_tag,
        sent_at=datetime(2026, 12, 20, 12, 0, tzinfo=UTC),
        text_after_tag=' тайник',
    )
    assert message.tag == long_tag[:50]


def test_parse_box_not_recognized_when_digits_too_long() -> None:
    message = Message.parse(
        chat_id=CHAT_ID,
        message_id=1,
        tag='#ересь',
        sent_at=datetime(2026, 12, 20, 12, 0, tzinfo=UTC),
        text_after_tag='12345678-1234-56 остальное',
    )
    assert message.box is None
    assert message.text == '12345678-1234-56 остальное'
    assert message.parcels == ['12345678-1234-56']


def test_parse_digits_only_message_keeps_rest_empty() -> None:
    """Регрессия as-is §10.4: срез хвоста по длине цифр, а не по их значению."""
    message = Message.parse(
        chat_id=CHAT_ID,
        message_id=1,
        tag='#ересь',
        sent_at=datetime(2026, 12, 20, 12, 0, tzinfo=UTC),
        text_after_tag=' 45',
    )
    assert message.box == 45
    assert message.text == ''


def test_annulation_tag_after_16_shifts_to_next_day() -> None:
    """Граница отчёта — 16:00 (пожелание владельца): дальше — следующий день."""
    message = Message.parse(
        chat_id=CHAT_ID,
        message_id=1,
        tag='#испорчен',
        sent_at=datetime(2026, 12, 20, 16, 1, tzinfo=UTC),
        text_after_tag=' 9854',
    )
    assert message.date == date(2026, 12, 21)
    assert message.is_annulation()


def test_annulation_tag_at_16_exactly_shifts_to_next_day() -> None:
    """Ровно 16:00 — уже «дальше»: 16:00 + 8 часов = полночь следующего дня."""
    message = Message.parse(
        chat_id=CHAT_ID,
        message_id=1,
        tag='#испорчен',
        sent_at=datetime(2026, 12, 20, 16, 0, tzinfo=UTC),
        text_after_tag=' 9854',
    )
    assert message.date == date(2026, 12, 21)


def test_annulation_tag_before_16_keeps_same_day() -> None:
    message = Message.parse(
        chat_id=CHAT_ID,
        message_id=1,
        tag='#испорчен',
        sent_at=datetime(2026, 12, 20, 15, 59, tzinfo=UTC),
        text_after_tag=' 9854',
    )
    assert message.date == date(2026, 12, 20)


def test_regular_tag_keeps_date() -> None:
    message = Message.parse(
        chat_id=CHAT_ID,
        message_id=1,
        tag='#ересь',
        sent_at=datetime(2026, 12, 20, 23, 30, tzinfo=UTC),
        text_after_tag=' 9854',
    )
    assert message.date == date(2026, 12, 20)
    assert not message.is_annulation()


def test_extract_box_without_digits() -> None:
    assert extract_box('повстанец') == (None, 'повстанец')


def test_extract_box_leading_spaces() -> None:
    assert extract_box('   42 ящик') == (42, ' ящик')


def test_extract_box_truncates_text_to_4000() -> None:
    box, text = extract_box('7' * 3999 + '8')
    assert box is None
    assert len(text) == 4000


def test_check_rejects_tag_without_hash() -> None:
    message = make_message(tag='ересь-без-решётки')
    with pytest.raises(HeresyTagMalformed):
        message.check()


def test_check_rejects_too_long_text() -> None:
    message = make_message(text='а' * 4001)
    with pytest.raises(MessageTextTooLong):
        message.check()


def test_check_errors_are_domain_errors() -> None:
    assert issubclass(HeresyTagMalformed, DomainError)
    assert issubclass(MessageTextTooLong, DomainError)


def test_heresy_repeat_on_instance() -> None:
    message = make_message()
    assert message.heresy_repeat(
        chat_id=CHAT_ID, tag='#ересь', box=9854, since=date(2026, 11, 1)
    )
    assert not message.heresy_repeat(
        chat_id=CHAT_ID, tag='#ересь', box=None, since=date(2026, 11, 1)
    )
    assert not message.heresy_repeat(
        chat_id=-999, tag='#ересь', box=9854, since=date(2026, 11, 1)
    )
    assert not message.heresy_repeat(
        chat_id=CHAT_ID, tag='#иная', box=9854, since=date(2026, 11, 1)
    )
    assert not message.heresy_repeat(
        chat_id=CHAT_ID, tag='#ересь', box=1111, since=date(2026, 11, 1)
    )
    assert not message.heresy_repeat(
        chat_id=CHAT_ID, tag='#ересь', box=9854, since=date(2026, 12, 20)
    )


def test_boxless_message_never_repeats() -> None:
    message = make_message(box=None)
    assert not message.heresy_repeat(
        chat_id=CHAT_ID, tag='#ересь', box=None, since=date(2026, 11, 1)
    )


def test_heresy_repeat_lazy_form_and_combinations() -> None:
    message = make_message()
    criteria = Message.heresy_repeat(
        chat_id=CHAT_ID, tag='#ересь', box=9854, since=date(2026, 11, 1)
    )
    other_chat = Message.heresy_repeat(
        chat_id=-999, tag='#ересь', box=9854, since=date(2026, 11, 1)
    )
    assert criteria.is_satisfied_by(message)
    assert not (~criteria).is_satisfied_by(message)
    assert (criteria & ~other_chat).is_satisfied_by(message)
    assert (criteria | other_chat).is_satisfied_by(message)
    assert not (criteria & other_chat).is_satisfied_by(message)
