"""Гейтвей аннуляций за дату по набору тэгов."""

from collections.abc import Sequence
from datetime import date

from classic.db_tools import Value

from duplicatus.app.queries.annulation.annulation_report import (
    AnnulationGateway,
    AnnulationRow,
)
from duplicatus.infra.db.constants import DbEngine


class PgAnnulationGateway(AnnulationGateway):
    def __init__(self, db: DbEngine) -> None:
        self._db = db

    def rows(
        self, chat_id: int, on_date: date, tags: Sequence[str]
    ) -> list[AnnulationRow]:
        return (
            self._db.query_from('gateways/annulation.sql.tmpl')
            .map_to(AnnulationRow, AnnulationRow=Value(AnnulationRow))
            .all(chat_id=chat_id, on_date=on_date, tags=list(tags))
        )
