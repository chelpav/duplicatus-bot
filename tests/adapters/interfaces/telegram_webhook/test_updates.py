"""Тесты ресурса вебхука: перевод протокола falcon (оркестратор фиктивный)."""

import pydantic
import pytest
from falcon import testing

from duplicatus.app.errors import AppError
from duplicatus.interfaces.telegram_webhook.app import create_app
from duplicatus.interfaces.telegram_webhook.resources.updates import UpdatesResource

SECRET = 'test-secret'


class FakeHandleUpdate:
    """Помнит апдейты; по желанию бросает заданную ошибку (конфигурация теста).

    Совпадает с протоколом UpdateHandler ресурса — наследоваться не от чего:
    оркестратор подставляет композит, интерфейс знает только метод run.
    """

    def __init__(self, error: Exception | None = None) -> None:
        self.payloads: list[object] = []
        self.error = error

    def run(self, payload: object) -> None:
        self.payloads.append(payload)
        if self.error is not None:
            raise self.error


def _client(fake: FakeHandleUpdate, secret: str = '') -> testing.TestClient:
    return testing.TestClient(
        create_app(updates=UpdatesResource(handle_update=fake, secret=secret))
    )


def test_update_passed_to_orchestrator() -> None:
    fake = FakeHandleUpdate()
    payload = {'update_id': 1, 'message': {'message_id': 2}}
    response = _client(fake).simulate_post('/updates', json=payload)
    assert response.status_code == 200
    assert fake.payloads == [payload]


def test_wrong_secret_is_forbidden() -> None:
    fake = FakeHandleUpdate()
    client = _client(fake, secret=SECRET)
    rejected = client.simulate_post('/updates', json={'update_id': 1})
    assert rejected.status_code == 403
    assert fake.payloads == []
    accepted = client.simulate_post(
        '/updates',
        json={'update_id': 1},
        headers={'X-Telegram-Bot-Api-Secret-Token': SECRET},
    )
    assert accepted.status_code == 200


def test_validation_error_is_400() -> None:
    with pytest.raises(pydantic.ValidationError) as exc_info:
        pydantic.TypeAdapter(int).validate_python('не число')
    fake = FakeHandleUpdate(error=exc_info.value)
    response = _client(fake).simulate_post('/updates', json={'update_id': 1})
    assert response.status_code == 400
    assert response.json[0]['type'] == 'ValidationError'


def test_app_error_is_422() -> None:
    fake = FakeHandleUpdate(error=AppError('ересь недопустима'))
    response = _client(fake).simulate_post('/updates', json={'update_id': 1})
    assert response.status_code == 422
    assert response.json == [
        {'type': 'AppError', 'msg': 'ересь недопустима', 'ctx': {}}
    ]
