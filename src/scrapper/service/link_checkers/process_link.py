from src.scrapper.service.database import DatabaseService
from src.scrapper.service.link_checkers.github_client import fetch_github_state
from src.scrapper.service.link_checkers.stackoverflow_client import (
    fetch_stackoverflow_state,
)
from src.scrapper.service.link_checkers.first_check import _is_first_scan
from src.scrapper.service.link_checkers.first_check import _save_dates_only
from src.scrapper.infrastructure.bot_client import notify_user
from datetime import datetime, timezone


def timestamp_to_iso(timestamp: int | None) -> str | None:
    if timestamp is None:
        return None
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )


def process_link(link: dict, link_type: str, db: DatabaseService):
    """
    Получает данные о новых событиях в GitHub или Stackoverflow и запускает процесс оповещения пользователя
    """
    state = {
        "last_commit_date": link["last_commit_date"],
        "last_issue_created_date": link["last_issue_created_date"],
        "last_issue_closed_date": link["last_issue_closed_date"],
        "last_pr_created_date": link["last_pr_created_date"],
        "last_pr_merged_date": link["last_pr_merged_date"],
        "last_pr_closed_date": link["last_pr_closed_date"],
        "last_answer_date": link["last_answer_date"],
        "last_comment_date": link["last_comment_date"],
    }

    if link_type == "github":
        new_events = fetch_github_state(url=link["url"], state=state)

        if _is_first_scan(link, link_type):
            _save_dates_only(link, new_events, link_type, db)
        else:
            process_github_events(link, new_events, db)

    elif link_type == "stackoverflow":
        new_events = fetch_stackoverflow_state(
            url=link["url"],
            last_answer_date=link["last_answer_date"],
            last_comment_date=link["last_comment_date"],
        )
        if _is_first_scan(link, link_type):
            _save_dates_only(link, new_events, link_type, db)
        else:
            process_stackoverflow_events(link, new_events, db)


def process_github_events(link: dict, events: dict, db: DatabaseService):
    """
    Проходит по каждому событию в events и отправляет пользователю сообщение с изменением
    :param link: ссылка на репозиторий GitHub
    :param events: данные по новым событиям, полученные из fetch_github_state
    :param db: объект db для взаимодействия с БД
    :return:
    """
    subscribers = db.get_subscribers_for_link(link["id"])
    if not subscribers:
        return

    for commit in events["commits"]:
        for chat_id in subscribers:
            notify_user(
                chat_id,
                f"======== Новый коммит ========"
                f"\n\n"
                f"Описание: {commit['message']}"
                f"\n\n"
                f"Автор: {commit["author"]}"
                f"\n\n"
                f"Дата: {timestamp_to_iso(commit["created_at"])}"
                f"\n\n"
                f"Ссылка: {commit['url']}",
            )

    if events["commits"]:
        max_date = max(c["created_at"] for c in events["commits"])
        db.update_link_date(link["id"], "last_commit_date", max_date)

    for issue in events["issues"]["opened"]:
        for chat_id in subscribers:
            notify_user(
                chat_id,
                f"======== Открыт issue #{issue["number"]} ========:"
                f"\n\n"
                f"Описание: {issue['title']}"
                f"\n\n"
                f"Автор: {issue["author"]}"
                f"\n\n"
                f"Дата открытия: {timestamp_to_iso(issue["created_at"])}"
                f"\n\n"
                f"Ссылка: {issue['url']}",
            )

    if events["issues"]["opened"]:
        max_date = max(i["created_at"] for i in events["issues"]["opened"])
        db.update_link_date(link["id"], "last_issue_created_date", max_date)

    for issue in events["issues"]["closed"]:
        for chat_id in subscribers:
            notify_user(
                chat_id,
                f"======== Закрыт issue #{issue["number"]} ========"
                f"\n\n"
                f"Описание: {issue['title']}"
                f"\n\n"
                f"Автор: {issue["author"]}"
                f"\n\n"
                f"Дата закрытия: {timestamp_to_iso(issue["created_at"])}"
                f"\n\n"
                f"Ссылка: {issue['url']}",
            )

    if events["issues"]["closed"]:
        max_date = max(i["closed_at"] for i in events["issues"]["closed"])
        db.update_link_date(link["id"], "last_issue_closed_date", max_date)

    for pr in events["pulls"]["opened"]:
        for chat_id in subscribers:
            notify_user(
                chat_id,
                f"======== Открыт Pull Request #{pr["number"]} ========"
                f"\n\n"
                f"Описание: {pr['title']}"
                f"\n\n"
                f"Автор: {pr["author"]}"
                f"\n\n"
                f"Дата открытия: {timestamp_to_iso(pr["created_at"])}"
                f"\n\n"
                f"Ссылка: {pr['url']}",
            )

    if events["pulls"]["opened"]:
        max_date = max(p["created_at"] for p in events["pulls"]["opened"])
        db.update_link_date(link["id"], "last_pr_created_date", max_date)

    for pr in events["pulls"]["merged"]:
        for chat_id in subscribers:
            notify_user(
                chat_id,
                f"======== Одобрен Pull Request #{pr["number"]} ========"
                f"\n\n"
                f"Описание: {pr['title']}"
                f"\n\n"
                f"Автор: {pr["author"]}"
                f"\n\n"
                f"Дата мерджа: {timestamp_to_iso(pr["merged_at"])}"
                f"\n\n"
                f"Ссылка: {pr['url']}",
            )

    if events["pulls"]["merged"]:
        max_date = max(p["merged_at"] for p in events["pulls"]["merged"])
        db.update_link_date(link["id"], "last_pr_merged_date", max_date)

    for pr in events["pulls"]["closed"]:
        for chat_id in subscribers:
            notify_user(
                chat_id,
                f"======== Отклонен Pull Request #{pr["number"]} ========"
                f"\n\n"
                f"Описание: {pr['title']}"
                f"\n\n"
                f"Автор: {pr["author"]}"
                f"\n\n"
                f"Дата закрытия: {timestamp_to_iso(pr["closed_at"])}"
                f"\n\n"
                f"Ссылка: {pr['url']}",
            )

    if events["pulls"]["closed"]:
        max_date = max(p["closed_at"] for p in events["pulls"]["closed"])
        db.update_link_date(link["id"], "last_pr_closed_date", max_date)


def process_stackoverflow_events(link: dict, events: dict, db: DatabaseService):
    subscribers = db.get_subscribers_for_link(link["id"])
    if not subscribers:
        return

    for answer in events["answers"]:
        for chat_id in subscribers:
            notify_user(
                chat_id, f"Новый ответ от {answer['owner']}\n{answer['body'][:200]}"
            )

    if events["answers"]:
        max_date = max(a["creation_date"] for a in events["answers"])
        db.update_link_date(link["id"], "last_answer_date", max_date)

    for comment in events["comments"]:
        for chat_id in subscribers:
            notify_user(
                chat_id,
                f"Новый комментарий от {comment['owner']}\n{comment['body'][:200]}",
            )

    if events["comments"]:
        max_date = max(c["creation_date"] for c in events["comments"])
        db.update_link_date(link["id"], "last_comment_date", max_date)
