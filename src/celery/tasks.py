from src.celery.celery_app import celery_app
import requests
from src.app.config import settings
from src.scrapper.storage import local_storage
from src.scrapper.service import check_all_links


@celery_app.task(name="src.celery.tasks.check_updates")
def check_updates():
    print("Функция запустилась")
    print(str(local_storage))

    for chat_id, item in local_storage.items():
        print(f"Начали обработку chat_id={chat_id}")

        print("Перед check_all_links")
        updated_links = check_all_links(chat_id)
        print(f"После check_all_links: {updated_links}")

        data = {
            "chat_id": chat_id,
            "updated_links": updated_links
        }

        print("Перед requests.post")
        response = requests.post(
            url=f"{settings.bot_api_url}/updates",
            json=data,
            timeout=10
        )
        print(f"После requests.post: status={response.status_code}")