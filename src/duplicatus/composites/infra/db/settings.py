"""Инстанс настроек БД: валидация окружения происходит при сборке композита."""

from duplicatus.infra.db.settings import DbSettings

settings = DbSettings()  # pyright: ignore[reportCallIssue]  # BaseSettings берёт значения из окружения; без pyright-плагина pydantic проверки не видит этого
