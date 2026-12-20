"""Инстанс гейтвея посылок."""

from duplicatus.composites.infra.db.engine import engine
from duplicatus.infra.db.gateways.parcels import PgParcelsGateway

pg_parcels_gateway = PgParcelsGateway(db=engine)
