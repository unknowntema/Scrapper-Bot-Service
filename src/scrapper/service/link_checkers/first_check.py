"""
Логика работы при первом сканировании ссылки - запоминаем текущее состояние, ничего не отправляем
"""

from src.scrapper.service.database import DatabaseService
from src.config.logger_setup import logger

_DATE_FIELDS = {
    "github": [
        "last_commit_date",
        "last_issue_created_date",
        "last_issue_closed_date",
        "last_pr_created_date",
        "last_pr_merged_date",
        "last_pr_closed_date",
    ],
    "stackoverflow": [
        "last_answer_date",
        "last_comment_date",
    ],
}


def _is_first_scan(link: dict, link_type: str) -> bool:
    return all(link[field] is None for field in _DATE_FIELDS[link_type])


def _save_dates_only(link: dict, events: dict, link_type: str, db: DatabaseService):
    """Первое сканирование - запоминаем текущее состояние, ничего не отправляем"""
    link_id = link["id"]

    if link_type == "github":
        if events["commits"]:
            max_date = max(c["created_at"] for c in events["commits"])
            db.update_link_date(link_id, "last_commit_date", max_date)

        if events["issues"]["opened"]:
            max_date = max(i["created_at"] for i in events["issues"]["opened"])
            db.update_link_date(link_id, "last_issue_created_date", max_date)

        if events["issues"]["closed"]:
            max_date = max(i["closed_at"] for i in events["issues"]["closed"])
            db.update_link_date(link_id, "last_issue_closed_date", max_date)

        if events["pulls"]["opened"]:
            max_date = max(p["created_at"] for p in events["pulls"]["opened"])
            db.update_link_date(link_id, "last_pr_created_date", max_date)

        if events["pulls"]["merged"]:
            max_date = max(p["merged_at"] for p in events["pulls"]["merged"])
            db.update_link_date(link_id, "last_pr_merged_date", max_date)

        if events["pulls"]["closed"]:
            max_date = max(p["closed_at"] for p in events["pulls"]["closed"])
            db.update_link_date(link_id, "last_pr_closed_date", max_date)

    elif link_type == "stackoverflow":
        if events["answers"]:
            max_date = max(a["creation_date"] for a in events["answers"])
            db.update_link_date(link_id, "last_answer_date", max_date)

        if events["comments"]:
            max_date = max(c["creation_date"] for c in events["comments"])
            db.update_link_date(link_id, "last_comment_date", max_date)

    logger.info("first_scan_completed", url=link["url"])
