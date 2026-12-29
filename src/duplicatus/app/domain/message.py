"""Агрегат «сообщение-ересь»: правила распознавания и хранения сообщений чата."""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from classic.criteria import Criteria, criteria

from duplicatus.app.domain.errors import DomainError

# Тэги-аннуляции: сообщения по ним попадают в отчёт аннуляций за дату отправки
# (со сдвигом времени ниже).
ANNULATION_TAGS: tuple[str, ...] = (
    '#испорчен',
    '#негабарит',
    '#демонтирован',
    '#физдубль',
    '#витрина',
)

# Тэги, повторы которых не считаются ересью: предупреждение в чат не шлётся.
WARNING_EXEMPT_TAGS: tuple[str, ...] = (
    '#инвентаризация',
    '#squadselection',
    '#токен',
    '#ошибкакурьера',
)

# Аннуляция, отправленная до 16:00, относится к отчёту того же дня, позже —
# следующего: к моменту отправки прибавляется 8 часов, и после 16:00 сумма
# переходит через полночь (отчёт приходит в 16:00, пожелание владельца чата).
ANNULATION_TIME_SHIFT = timedelta(hours=8)

# Номер постомата — первые цифры после тэга, не длиннее шести знаков
# (длиннее — это уже номер посылки, а не постомат).
_MAX_BOX_DIGITS = 6

# Хранилище режет поля: тэг — до 50 знаков, текст — до 4000, посылка — до 60.
_MAX_TAG_LENGTH = 50
_MAX_TEXT_LENGTH = 4000
_MAX_PARCEL_LENGTH = 60

# Номер посылки: «12345678-1234-56» или код «pl-…» (регулярка исходного бота).
_PARCEL_RE = re.compile(r'\d{8,10}-\d{4}-\d{1,3}|pl-[^\s, ^, ^. ]{1,60}')


class HeresyTagMalformed(DomainError):
    def __str__(self) -> str:
        return 'Тэг ереси должен начинаться с # и быть не длиннее 50 знаков'


@dataclass
class MessageTextTooLong(DomainError):
    length: int

    def __str__(self) -> str:
        return f'Текст сообщения длиннее {_MAX_TEXT_LENGTH} знаков: {self.length}'


@dataclass
class ParcelCodeTooLong(DomainError):
    code: str

    def __str__(self) -> str:
        return f'Номер посылки длиннее {_MAX_PARCEL_LENGTH} знаков: {self.code}'


def extract_box(text: str) -> tuple[int | None, str]:
    """Номер постомата — первые цифры текста (лидовые пробелы пропускаются).

    Возвращает (номер, остаток текста). Если цифр больше шести или текст не
    начинается с цифр — номер не распознан, остаток равен всему тексту
    (обрезанному до 4000 знаков, как в исходном боте).
    """
    string = text[:_MAX_TEXT_LENGTH]
    digits = ''
    for idx, char in enumerate(string):
        if not digits and char.isspace():
            continue
        if char.isdigit():
            digits += char
            if len(digits) > _MAX_BOX_DIGITS:
                return (None, string)
        elif digits:
            return (int(digits), string[idx:])
        else:
            return (None, string)
    if digits:
        # строка закончилась, пока копились цифры: хвоста после номера нет
        return (int(digits), '')
    return (None, string)


@dataclass
class Message:
    """Корень агрегата: сообщение чата с тэгом ереси.

    Хранится по естественному ключу (chat_id, message_id). `date` — дата
    отправки с учётом сдвига аннуляций, по ней идут выборки отчётов.
    """

    chat_id: int
    message_id: int
    tag: str
    sent_at: datetime
    box: int | None
    text: str
    parcels: list[str]
    date: date
    inner_id: int | None = None

    def check(self) -> None:
        if not self.tag.startswith('#') or len(self.tag) > _MAX_TAG_LENGTH:
            raise HeresyTagMalformed
        if len(self.text) > _MAX_TEXT_LENGTH:
            raise MessageTextTooLong(length=len(self.text))
        for parcel in self.parcels:
            if len(parcel) > _MAX_PARCEL_LENGTH:
                raise ParcelCodeTooLong(code=parcel)

    def is_annulation(self) -> bool:
        return self.tag in ANNULATION_TAGS

    @classmethod
    def parse(
        cls,
        *,
        chat_id: int,
        message_id: int,
        tag: str,
        sent_at: datetime,
        text_after_tag: str,
    ) -> Message:
        """Собирает сообщение из данных чата: тэг, постомат, посылки, дата."""
        normalized_tag = tag.lower()[:_MAX_TAG_LENGTH]
        box, text = extract_box(text_after_tag)
        parcels = _PARCEL_RE.findall(text_after_tag)
        effective_at = (
            sent_at + ANNULATION_TIME_SHIFT
            if normalized_tag in ANNULATION_TAGS
            else sent_at
        )
        return cls(
            chat_id=chat_id,
            message_id=message_id,
            tag=normalized_tag,
            sent_at=sent_at,
            box=box,
            text=text,
            parcels=parcels,
            date=effective_at.date(),
        )

    @criteria
    def heresy_repeat(
        self, *, chat_id: int, tag: str, box: int | None, since: date
    ) -> bool:
        """Повтор ереси: тот же тэг на том же постомате того же чата позже даты."""
        return (
            self.chat_id == chat_id
            and self.tag == tag
            and box is not None
            and self.box == box
            and self.date > since
        )


class MessagesRepo(ABC):
    """Хранилище сообщений: save — идемпотентная запись по (chat_id, message_id)."""

    @abstractmethod
    def save(self, message: Message) -> Message: ...

    @abstractmethod
    def find(self, criteria: Criteria[Message]) -> list[Message]: ...
