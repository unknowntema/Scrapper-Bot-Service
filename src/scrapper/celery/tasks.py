from src.scrapper.celery.celery_app import celery_app
from src.config.logger_setup import logger
from src.scrapper.service.database import DatabaseService
from src.config.settings import settings

from src.scrapper.service.link_checkers.process_link import process_link


@celery_app.task
def check_updates() -> None:
    """
    Получает пакет ссылок и запускает их проверку
    """
    db = DatabaseService()
    batch_size = settings.batch_size

    for link_type in ("github", "stackoverflow"):
        offset = 0
        while True:
            links = db.get_links_batch(link_type, batch_size, offset)
            if not links:
                break

            for link in links:
                try:
                    process_link(link, link_type, db)
                except Exception:
                    logger.exception("failed_to_process_link", url=link["url"])

            offset += batch_size
