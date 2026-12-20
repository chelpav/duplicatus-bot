"""Инстанс гейтвея полной статы."""

from duplicatus.composites.infra.db.engine import engine
from duplicatus.infra.db.gateways.full_stats import PgFullStatsGateway

pg_full_stats_gateway = PgFullStatsGateway(db=engine)
