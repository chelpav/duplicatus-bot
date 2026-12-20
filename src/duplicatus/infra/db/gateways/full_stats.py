"""Гейтвей полной статы: все события по тэгам за период."""

from datetime import date

from classic.db_tools import Value

from duplicatus.app.queries.stats.full_stats import FullStatsGateway, FullStatsRow
from duplicatus.infra.db.constants import DbEngine


class PgFullStatsGateway(FullStatsGateway):
    def __init__(self, db: DbEngine) -> None:
        self._db = db

    def rows(self, chat_id: int, tag: str | None, since: date) -> list[FullStatsRow]:
        return (
            self._db.query_from('gateways/full_stats.sql.tmpl')
            .map_to(FullStatsRow, FullStatsRow=Value(FullStatsRow))
            .all(chat_id=chat_id, tag=f'#{tag}' if tag else None, since=since)
        )
