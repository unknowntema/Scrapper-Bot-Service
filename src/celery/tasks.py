from src.celery.celery_app import celery_app
import requests
from src.app.config import settings
from src.scrapper.service import check_all_links
from src.redis.rediska import redis_user

@celery_app.task
def check_updates():

    keys = redis_user.keys()
    print(keys)
    for chat_id in keys:
        try:
            int(chat_id)
            updated_links = check_all_links(chat_id)
            data = {
            "chat_id": int(chat_id),
            "updated_links": updated_links
            }
            response = requests.post(
                url=f"{settings.bot_api_url}/updates",
                json=data,
                timeout=10
            )
            print("Отправлен запрос на /updates")
        except Exception:
            ...
            print('Улетели в exception')