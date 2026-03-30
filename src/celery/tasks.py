from src.celery.celery_app import celery_app
import requests
from src.scrapper.service.service_updates import check_all_links
from src.app.logger import logger
from src.scrapper.service.service_database import DatabaseService
from src.config import settings

package_size = settings.package_size
flows_number = settings.flows_number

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