"""
Отправляет на API бота данные изменений по ссылкам
"""

import requests
from src.config.settings import settings
from src.config.logger_setup import logger


def notify_user(chat_id: int, link: str) -> None:
    data = {"chat_id": chat_id, "updated_links": [link]}
    try:
        response = requests.post(
            url=f"{settings.bot_api_url}/updates",
            json=data,
            timeout=10,
        )
        response.raise_for_status()
    except requests.exceptions.RequestException:
        logger.exception("notify_user_failed", chat_id=chat_id, link=link)