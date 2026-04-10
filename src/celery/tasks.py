from src.celery.celery_app import celery_app
import requests
from src.scrapper.service.updates import check_all_links
from src.config.logger_setup import logger
from src.scrapper.service.database import DatabaseService
from src.config.settings import settings


db = DatabaseService()

@celery_app.task
def check_updates():

    chat_ids = db.get_all_chat_ids()
    for chat_id in chat_ids:
        try:
            updated_links = check_all_links(chat_id)
            data = {
            "chat_id": int(chat_id),
            "updated_links": updated_links
            }
            requests.post(
                url=f"{settings.bot_api_url}/updates",
                json=data,
                timeout=10
            )
            logger.info("Request was sent on /updates")
        except Exception as e:
            logger.error(e)