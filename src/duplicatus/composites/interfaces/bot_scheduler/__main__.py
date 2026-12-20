"""Запуск планировщика (вызывается только как модуль)."""

import logging

from duplicatus.composites.interfaces.bot_scheduler.scheduler import scheduler

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    scheduler.run()
