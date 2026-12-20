# Зависимости ставятся глобально pip'ом из pyproject.toml — контейнер
# однозадачный, venv внутри не нужен (решение зафиксировано в docs/modernization-plan.md).
FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY pyproject.toml ./
COPY src/ ./src/
RUN pip install .

RUN useradd --create-home --uid 1000 bot
USER bot

# Режим запуска задаётся docker-compose (webhook / long polling / scheduler / миграции)
