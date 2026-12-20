"""Стикеры бота: file_id — контракт Telegram, поэтому живёт в интеграции."""

from duplicatus.app.answers import AnswerFlavor

ANGRY_STICKER = (
    'CAACAgIAAx0CUY3SmQADaWDK8pAi8kINGqTRtYnFlh3usl9OAAJVjgACns4LAAHX-7GyV6cPqh8E'
)

STICKERS: dict[AnswerFlavor, str] = {
    AnswerFlavor.greetings: (
        'CAACAgIAAx0CUY3SmQAD6WDLZvabyvbYqVFIbaoQbnscdJo5AAJGjgACns4LAAH8tdewp4xMyx8E'
    ),
    AnswerFlavor.wow: (
        'CAACAgIAAx0CUY3SmQACAZFgzHbfhTzZYkZyxJEXn08ikOZxDgACRI4AAp7OCwABWtubwPUXhYgfBA'
    ),
    AnswerFlavor.heart: (
        'CAACAgIAAx0CUY3SmQAD8WDLaLxPN3IP-P3duQRhRZrLPGc2AAJTjgACns4LAAHXVymnLir_EB8E'
    ),
    AnswerFlavor.nothing: (
        'CAACAgIAAx0CUY3SmQADcGDK9WAjd7nAGr0lY7mOtRxW9G2QAAJOjgACns4LAAG8FFueEEC6hR8E'
    ),
    AnswerFlavor.incorrect: (
        'CAACAgIAAx0CUY3SmQAD6mDLZ37gWoeUIBa-lrq-dCiTB4qtAAJNjgACns4LAAEolah6dxdutB8E'
    ),
    AnswerFlavor.angry: ANGRY_STICKER,
}
