from celery import Celery

celery_app = Celery(
    "scrapper",
    broker="redis://redis_db:6379/1")


celery_app.conf.beat_schedule = {
    "run-test-every-10-seconds": {
        "task": "src.celery.tasks.check_updates",
        "schedule": 10.0,
    },
}

import src.celery.tasks
