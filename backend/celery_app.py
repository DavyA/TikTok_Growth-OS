import os

from celery import Celery

from app.config import get_settings


settings = get_settings()

os.environ.setdefault("FORKED_BY_MULTIPROCESSING", "1")

celery = Celery(
    "tiktok_growth_os",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks"],
)

celery.conf.beat_schedule = {
    "incremental-sync-every-6h": {
        "task": "app.tasks.incremental_sync",
        "schedule": 60 * 60 * 6,
    }
}


@celery.task
def ping() -> str:
    return "pong"
