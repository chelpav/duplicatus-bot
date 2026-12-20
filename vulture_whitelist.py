"""Белый список vulture.

Сюда попадают имена, вызываемые через фреймворки и потому невидимые статическому
анализу: методы ресурсов falcon (`on_get`/`on_post`), фикстуры pytest,
`__post_init__` датаклассов. Пополняется по мере появления таких мест.
"""


def _messenger_and_gateway_params(
    sticker: str, file_name: str, tags: list[str], migrated_db: None
) -> list[object]:
    """Имена параметров ABC-методов и фикстуры-состояния; реализации в адаптерах."""
    return [sticker, file_name, tags, migrated_db]


def _session_fixture_markers(test_env: None) -> object:
    """Параметр-маркер: фиксирует зависимость теста от порядка поднятия окружения."""
    return test_env
