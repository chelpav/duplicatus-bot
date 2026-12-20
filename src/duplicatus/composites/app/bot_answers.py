"""Инстансы запросов бота и их пакет BotAnswers."""

import logging

from duplicatus.app.bot_answers import BotAnswers
from duplicatus.app.queries.annulation.annulation_report import GetAnnulationReport
from duplicatus.app.queries.greet import Greet
from duplicatus.app.queries.help import GetBotHelp
from duplicatus.app.queries.messages.messages_report import GetMessagesReport
from duplicatus.app.queries.parcels.parcels_report import GetParcelsReport
from duplicatus.app.queries.stats.full_stats import GetFullStats
from duplicatus.app.queries.stats.short_stats import GetShortStats
from duplicatus.composites.infra.db.gateways.annulation import pg_annulation_gateway
from duplicatus.composites.infra.db.gateways.full_stats import pg_full_stats_gateway
from duplicatus.composites.infra.db.gateways.messages import pg_messages_gateway
from duplicatus.composites.infra.db.gateways.parcels import pg_parcels_gateway
from duplicatus.composites.infra.db.gateways.short_stats import pg_short_stats_gateway

logger = logging.getLogger(__name__)

get_bot_help = GetBotHelp()
greet = Greet()
get_short_stats = GetShortStats(gateway=pg_short_stats_gateway, logger=logger)
get_full_stats = GetFullStats(gateway=pg_full_stats_gateway, logger=logger)
get_parcels_report = GetParcelsReport(gateway=pg_parcels_gateway, logger=logger)
get_messages_report = GetMessagesReport(gateway=pg_messages_gateway, logger=logger)
get_annulation_report = GetAnnulationReport(
    gateway=pg_annulation_gateway, logger=logger
)

bot_answers = BotAnswers(
    get_help=get_bot_help,
    greet=greet,
    short_stats=get_short_stats,
    full_stats=get_full_stats,
    parcels_report=get_parcels_report,
    messages_report=get_messages_report,
    annulation_report=get_annulation_report,
)
