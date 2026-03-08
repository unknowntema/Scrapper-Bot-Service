from celery import Celery

celery_app = Celery(
    "scrapper",
    broker="redis://localhost:6379/0")


celery_app.conf.beat_schedule = {
    "run-test-every-15-seconds": {
        "task": "src.celery.tasks.check_updates",
        "schedule": 15.0,
    },
}

import src.celery.tasks