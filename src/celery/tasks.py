from src.celery.celery_app import celery_app
import requests
from src.app.config import settings
from src.scrapper.service.service_updates import check_all_links
from src.redis.rediska import redis_user
from src.app.logger import logger
from src.scrapper.service.service_database import DatabaseService

db = DatabaseService()

@celery_app.task
def check_updates():

    chat_ids = db.get_all_chat_ids()
    logger.info(f"chat_ids: {chat_ids}")
    for chat_id in chat_ids:
        try:
            logger.info("Перед check_all_links")
            updated_links = check_all_links(chat_id)
            logger.info("После check_all_links")
            data = {
            "chat_id": int(chat_id),
            "updated_links": updated_links
            }
            response = requests.post(
                url=f"{settings.bot_api_url}/updates",
                json=data,
                timeout=10
            )
            logger.info("Отправлен запрос на /updates")
        except Exception as e:
            logger.error(e)