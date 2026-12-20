"""Инстанс гейтвея аннуляций (для запроса) и гейтвея ежедневной команды."""

from duplicatus.composites.infra.db.engine import engine
from duplicatus.infra.db.gateways.annulation import PgAnnulationGateway
from duplicatus.infra.db.gateways.daily_annulations import PgDailyAnnulationsGateway

pg_annulation_gateway = PgAnnulationGateway(db=engine)
pg_daily_annulations_gateway = PgDailyAnnulationsGateway(db=engine)
