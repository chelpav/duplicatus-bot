"""Гейтвей посылок: события с номерами посылок за период."""

from datetime import date

from classic.db_tools import Value

from duplicatus.app.queries.parcels.parcels_report import ParcelsGateway, ParcelsRow
from duplicatus.infra.db.constants import DbEngine


class PgParcelsGateway(ParcelsGateway):
    def __init__(self, db: DbEngine) -> None:
        self._db = db

    def rows(self, chat_id: int, tag: str | None, since: date) -> list[ParcelsRow]:
        return (
            self._db.query_from('gateways/parcels.sql.tmpl')
            .map_to(ParcelsRow, ParcelsRow=Value(ParcelsRow))
            .all(chat_id=chat_id, tag=f'#{tag}' if tag else None, since=since)
        )
