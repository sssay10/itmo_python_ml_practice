"""Celery application (broker + beat schedule)."""

from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "wine_ml",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["workers.tasks"],
)

celery_app.conf.update(
    timezone="UTC",
    task_default_queue="wine_ml",
    beat_schedule={
        "loyalty-recalculate-monthly": {
            "task": "workers.tasks.recalculate_loyalty_monthly",
            "schedule": crontab(day_of_month=1, hour=0, minute=5),
        },
    },
)
