"""Инстанс гейтвея краткой статы."""

from duplicatus.composites.infra.db.engine import engine
from duplicatus.infra.db.gateways.short_stats import PgShortStatsGateway

pg_short_stats_gateway = PgShortStatsGateway(db=engine)
