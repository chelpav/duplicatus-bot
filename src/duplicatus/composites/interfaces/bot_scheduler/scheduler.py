"""Планировщик фоновых задач: расписание задаётся литералами при регистрации."""

from zoneinfo import ZoneInfo

from classic.scheduler import Scheduler

from duplicatus.app.commands.daily.send_daily_annulation import (
    SendDailyAnnulationParams,
)
from duplicatus.app.commands.daily.send_everyday_message import (
    SendEverydayMessageParams,
)
from duplicatus.composites.app.commands.daily.send_daily_annulation import (
    send_daily_annulation,
)
from duplicatus.composites.app.commands.daily.send_everyday_message import (
    send_everyday_message,
)
from duplicatus.composites.interfaces.bot_scheduler.settings import settings


def register_tasks(scheduler: Scheduler) -> Scheduler:
    """Регистрирует задачи бота; отдельная функция — для теста сборки."""
    scheduler.by_cron(
        settings.ANNULATION_CRON,
        send_daily_annulation.run,
        kwargs={'params': SendDailyAnnulationParams(chat_id=settings.CHAT_ID)},
    )
    scheduler.by_cron(
        settings.EVERYDAY_CRON,
        send_everyday_message.run,
        kwargs={'params': SendEverydayMessageParams(chat_id=settings.CHAT_ID)},
    )
    return scheduler


scheduler = register_tasks(Scheduler(tz=ZoneInfo(settings.TZ)))
