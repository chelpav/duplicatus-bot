import pytest

from duplicatus.app.errors import AppError


def test_app_error_is_exception() -> None:
    assert issubclass(AppError, Exception)


def test_app_error_carries_message() -> None:
    with pytest.raises(AppError, match='ересь'):
        raise AppError('ересь')
