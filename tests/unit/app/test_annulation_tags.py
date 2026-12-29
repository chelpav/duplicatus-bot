"""Сверка копий набора тэгов-аннуляций: домен, команда и запрос (CQRS)."""

from duplicatus.app.commands.daily.send_daily_annulation import (
    ANNULATION_TAGS as COMMAND_TAGS,
)
from duplicatus.app.domain.message import ANNULATION_TAGS as DOMAIN_TAGS
from duplicatus.app.queries.annulation.annulation_report import (
    ANNULATION_TAGS as QUERY_TAGS,
)


def test_annulation_tags_copies_match() -> None:
    """Каждый слой хранит свою копию (импорты между ними запрещены), набор один."""
    assert COMMAND_TAGS == DOMAIN_TAGS == QUERY_TAGS
