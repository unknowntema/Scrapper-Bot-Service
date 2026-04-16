from celery import Celery
from src.config.settings import settings

celery_app = Celery(
    "scrapper",
    broker=f"redis://{settings.redis_host_celery_tasks}:{settings.redis_port_celery_tasks}/{settings.redis_db_celery_tasks}",
)


celery_app.conf.beat_schedule = {
    f"run-test-every-{settings.celery_beat_interval_seconds}-seconds": {
        "task": "src.scrapper.celery.tasks.check_updates",
        "schedule": int(settings.celery_beat_interval_seconds),
    },
}

from src.scrapper.celery.tasks import check_updates  # noqa: E402, F401
