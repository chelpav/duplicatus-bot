"""Инстанс ежедневной команды аннуляций."""

import logging
from zoneinfo import ZoneInfo

from duplicatus.app.commands.daily.send_daily_annulation import SendDailyAnnulation
from duplicatus.composites.infra.db.gateways.annulation import (
    pg_daily_annulations_gateway,
)
from duplicatus.composites.integrations.telegram.client import client
from duplicatus.composites.integrations.telegram.settings import settings

logger = logging.getLogger(__name__)

send_daily_annulation = SendDailyAnnulation(
    gateway=pg_daily_annulations_gateway,
    messenger=client,
    logger=logger,
    # граница дня аннуляций — в той же таймзоне, в которой датируются сообщения
    tz=ZoneInfo(settings.TZ),
)
