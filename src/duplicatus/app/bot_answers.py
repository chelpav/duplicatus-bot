"""Пакет ответов бота: инстансы собирает композит, оркестрирует handle_update."""

from dataclasses import dataclass

from duplicatus.app.queries.annulation.annulation_report import GetAnnulationReport
from duplicatus.app.queries.greet import Greet
from duplicatus.app.queries.help import GetBotHelp
from duplicatus.app.queries.messages.messages_report import GetMessagesReport
from duplicatus.app.queries.parcels.parcels_report import GetParcelsReport
from duplicatus.app.queries.stats.full_stats import GetFullStats
from duplicatus.app.queries.stats.short_stats import GetShortStats


@dataclass(frozen=True)
class BotAnswers:
    """Ответы на все команды бота; передачи через конструктор, без бизнес-логики."""

    get_help: GetBotHelp
    greet: Greet
    short_stats: GetShortStats
    full_stats: GetFullStats
    parcels_report: GetParcelsReport
    messages_report: GetMessagesReport
    annulation_report: GetAnnulationReport
