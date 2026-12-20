"""Гейтвей краткой статы: выборка по тэгу/боксу за период."""

from datetime import date

from classic.db_tools import Value

from duplicatus.app.queries.stats.short_stats import ShortStatsGateway, ShortStatsRow
from duplicatus.infra.db.constants import DbEngine


class PgShortStatsGateway(ShortStatsGateway):
    def __init__(self, db: DbEngine) -> None:
        self._db = db

    def recent(
        self, chat_id: int, tag: str | None, box: int | None, since: date
    ) -> list[ShortStatsRow]:
        return (
            self._db.query_from('gateways/short_stats.sql.tmpl')
            .map_to(ShortStatsRow, ShortStatsRow=Value(ShortStatsRow))
            .all(
                chat_id=chat_id,
                tag=f'#{tag}' if tag else None,
                box=box,
                since=since,
            )
        )
