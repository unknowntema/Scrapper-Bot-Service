from src.scrapper.celery.celery_app import celery_app
import requests
from src.scrapper.service.updates import check_all_links
from src.config.logger_setup import logger
from src.scrapper.service.database import DatabaseService
from src.config.settings import settings


@celery_app.task
def check_updates():
    try:
        db = DatabaseService()
        chat_ids = db.get_all_chat_ids()

        for chat_id in chat_ids:
            try:
                updated_links = check_all_links(chat_id, db)
                data = {"chat_id": int(chat_id), "updated_links": updated_links}

                response = requests.post(
                    url=f"{settings.bot_api_url}/updates", json=data, timeout=10
                )

                if response.status_code != 201:
                    logger.error(
                        "failed_to_send_updates",
                        status_code=response.status_code,
                        chat_id=chat_id,
                    )

            except Exception:
                logger.exception("check_updates_failed_to_send_request")

    except Exception:
        logger.exception("check_updates_failed_to_get_chat_ids")
