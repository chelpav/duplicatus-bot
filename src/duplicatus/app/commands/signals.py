"""Сигналы приложения."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HeresyRepeated:
    """Ересь повторно замечена на постомате — чат нужно предупредить."""

    chat_id: int
    box: int
    tag: str
    count: int
    interval_days: int
