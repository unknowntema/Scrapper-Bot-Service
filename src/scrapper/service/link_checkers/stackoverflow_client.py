"""
Логика проверки ссылок Stackoverflow
"""

import requests
from src.config.logger_setup import logger

_SO_BASE = "https://api.stackexchange.com/2.3/questions"
_SO_COMMON = "site=stackoverflow&order=desc&sort=creation&filter=withbody"


def _extract_so_question_id(url: str) -> str:
    base = "https://stackoverflow.com/questions/"
    return str(url).replace(base, "").split("/")[0]


def so_question_url(url: str) -> str:
    qid = _extract_so_question_id(url)
    return f"{_SO_BASE}/{qid}?site=stackoverflow&filter=withbody"


def so_answers_url(url: str) -> str:
    qid = _extract_so_question_id(url)
    return f"{_SO_BASE}/{qid}/answers?{_SO_COMMON}"


def so_comments_url(url: str) -> str:
    qid = _extract_so_question_id(url)
    return f"{_SO_BASE}/{qid}/comments?{_SO_COMMON}"


def fetch_stackoverflow_question_data(url: str) -> dict | None:
    api_url = so_question_url(url)
    try:
        response = requests.get(url=api_url, timeout=20)
        response.raise_for_status()
    except requests.exceptions.RequestException:
        logger.exception("stackoverflow_api_request_failed", url=url)
        return None

    items = response.json().get("items", [])
    if not items:
        return None

    item = items[0]
    return {
        "owner": item["owner"]["display_name"],
        "creation_date": item["creation_date"],
        "title": item["title"],
        "body": item["body"],
    }


def _fetch_stackoverflow_items(
    api_url: str,
    last_creation_date: int | None = None,
) -> list[dict]:
    """

    :param api_url: ссылка на api stackoverflow
    :param last_creation_date: дата последнего ответа или коммента к вопросу в БД
    :return: список словарей с данными новых ответов или комментариев в зависимости от переданного api_url
    """
    try:
        response = requests.get(url=api_url, timeout=20)
        response.raise_for_status()
    except requests.exceptions.RequestException:
        logger.exception("stackoverflow_api_request_failed", url=api_url)
        return []

    items = response.json().get("items", [])

    result = []
    for item in items:
        creation_date = item["creation_date"]
        if last_creation_date is not None and creation_date <= last_creation_date:
            break
        result.append(
            {
                "owner": item["owner"]["display_name"],
                "creation_date": creation_date,
                "body": item["body"],
            }
        )
    return result


def fetch_stackoverflow_answers_state(
    url: str,
    last_creation_date: int | None = None,
) -> list[dict]:
    """

    :param url: ссылка stackoverflow issue
    :param last_creation_date: дата последнего ответа на вопрос в БД
    :return: словари данных новых появившихся ответов
    """
    return _fetch_stackoverflow_items(so_answers_url(url), last_creation_date)


def fetch_stackoverflow_comments_state(
    url: str,
    last_creation_date: int | None = None,
) -> list[dict]:
    """

    :param url: ссылка stackoverflow issue
    :param last_creation_date: дата последнего комментария к вопросу в БД
    :return: словари данных новых появившихся комментариев
    """
    return _fetch_stackoverflow_items(so_comments_url(url), last_creation_date)


def fetch_stackoverflow_state(
    url: str,
    last_answer_date: int | None = None,
    last_comment_date: int | None = None,
) -> dict | None:
    """
    Консолидирует информацию о вопросе, ответах, и комментариях в один словарь данных
    :param url: ссылка stackoverflow issue
    :param last_answer_date: дата последнего ответа на вопрос в БД
    :param last_comment_date: дата последнего комментария к вопросу в БД
    :return: словарь данных вопроса: заголовок вопроса, описание вопроса, новые ответы и комментарии
    """
    question = fetch_stackoverflow_question_data(url)
    if question is None:
        return None

    return {
        "title": question["title"],
        "body": question["body"],
        "answers": fetch_stackoverflow_answers_state(url, last_answer_date),
        "comments": fetch_stackoverflow_comments_state(url, last_comment_date),
    }
