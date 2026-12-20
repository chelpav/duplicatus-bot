"""Инстанс ежедневной команды аннуляций."""

import logging

from duplicatus.app.commands.daily.send_daily_annulation import SendDailyAnnulation
from duplicatus.composites.infra.db.gateways.annulation import (
    pg_daily_annulations_gateway,
)
from duplicatus.composites.integrations.telegram.client import client

logger = logging.getLogger(__name__)

send_daily_annulation = SendDailyAnnulation(
    gateway=pg_daily_annulations_gateway, messenger=client, logger=logger
)
