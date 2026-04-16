from src.scrapper.celery.celery_app import celery_app
from src.scrapper.service.link_checker import fetch_current_state
from src.config.logger_setup import logger
from src.scrapper.service.database import DatabaseService
from src.config.settings import settings
from src.scrapper.infrastructure.bot_client import notify_user

@celery_app.task
def check_updates():
    db = DatabaseService()
    batch_size = settings.batch_size
    offset = 0

    while True:
        links = db.get_links_batch(limit=batch_size, offset=offset)
        if not links:
            break

        for link in links:
            try:
                new_state = fetch_current_state(link["url"])
            except Exception:
                logger.exception("failed_to_fetch", url=link["url"])
                continue

            subscribers = db.get_subscribers_for_link(link["id"])

            for sub in subscribers:
                if sub["last_state"] is None:
                    db.update_link_state(sub["subscription_id"], new_state)
                    continue

                if sub["last_state"] != new_state:
                    db.update_link_state(sub["subscription_id"], new_state)
                    notify_user(sub["tg_chat_id"], link["url"])

        offset += batch_size
