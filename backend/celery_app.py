"""
Radar Reputacional — Celery application config.
"""

from celery import Celery
from datetime import timedelta

from src.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "radar_reputacional",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["src.coleta.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Sao_Paulo",
    enable_utc=True,
    task_track_started=True,
    beat_schedule={
        "coleta-automatica-por-organizacao": {
            "task": "coleta.coletar_por_organizacoes",
            "schedule": timedelta(minutes=max(1, settings.coleta_interval_minutes)),
        }
    },
)
