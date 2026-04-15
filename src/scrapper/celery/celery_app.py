from celery import Celery
from src.config.settings import settings

celery_app = Celery(
    "scrapper",
    broker=f"redis://{settings.redis_host_celery_tasks}:{settings.redis_port_celery_tasks}/{settings.redis_db_celery_tasks}",
)


celery_app.conf.beat_schedule = {
    "run-test-every-60-seconds": {
        "task": "src.scrapper.celery.tasks.check_updates",
        "schedule": 60.0,
    },
}

from src.scrapper.celery.tasks import check_updates  # noqa: E402, F401
