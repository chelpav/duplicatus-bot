"""Гейтвей аннуляций за дату для ежедневной команды планировщика."""

from collections.abc import Sequence
from datetime import date

from classic.db_tools import Value

from duplicatus.app.commands.daily.send_daily_annulation import (
    DailyAnnulationRow,
    DailyAnnulationsGateway,
)
from duplicatus.infra.db.constants import DbEngine

# Тот же SQL, что у гейтвея запроса, но маппинг в DTO команды:
# префикс колонок у шаблона один, а тип результата задаётся здесь.
_ANNULATION_SQL = 'gateways/annulation.sql.tmpl'


class PgDailyAnnulationsGateway(DailyAnnulationsGateway):
    def __init__(self, db: DbEngine) -> None:
        self._db = db

    def rows(
        self, chat_id: int, on_date: date, tags: Sequence[str]
    ) -> list[DailyAnnulationRow]:
        query = self._db.query_from(_ANNULATION_SQL)
        return query.map_to(
            DailyAnnulationRow,
            'AnnulationRow',
            AnnulationRow=Value(DailyAnnulationRow),
        ).all(chat_id=chat_id, on_date=on_date, tags=list(tags))
