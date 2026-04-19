"""
Логика проверки ссылок GitHub
"""

import requests
from src.config.logger_setup import logger
from datetime import datetime
from src.config.settings import settings

_GH_BASE = "https://api.github.com/repos"
_GH_COMMON = "state=all&sort=created&direction=desc"


def iso_to_timestamp(iso: str | None) -> int | None:
    """
    Переводит ISO-формат даты в Unix timestamp
    :param iso: iso timestamp
    :return: unix timestamp
    """
    if iso is None:
        return None
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp())


def _extract_gh_repo(url: str) -> str:
    """
    Извлекает из ссылки на репо строку вида {user}/{repo}
    :param url: ссылка на GitHub репозиторий
    :return: строку формата {user}/{repo}
    """
    base = "https://github.com/"
    return str(url).replace(base, "").rstrip("/")


def gh_commits_url(url: str) -> str:
    """
    Преобразует ссылку на репо в ссылку для обращения в GitHub API в данные commits
    :param url: ссылка на GitHub репозиторий
    :return: ссылка для обращения в GitHub API в данные commits
    """
    repo = _extract_gh_repo(url)
    return f"{_GH_BASE}/{repo}/commits"


def gh_issues_url(
    url: str,
    state: str = "all",
    sort: str = "created",
    direction: str = "desc",
) -> str:
    """
    Преобразует ссылку на репо в ссылку для обращения в GitHub API в данные issues
    :param url: ссылка на GitHub репозиторий
    :param state: какие issues возвращать: all, opened, closed
    :param sort: по какому полю сортировать: created, updated, closed
    :param direction: направление сортировки: по убыванию, по возрастанию
    :return: ссылка для обращения в GitHub API в данные issues
    """
    repo = _extract_gh_repo(url)
    return f"{_GH_BASE}/{repo}/issues?state={state}&sort={sort}&direction={direction}"


def gh_pulls_url(
    url: str,
    state: str = "all",
    sort: str = "created",
    direction: str = "desc",
) -> str:
    """
    Преобразует ссылку на репо в ссылку для обращения в GitHub API в данные pull requests
    :param url: ссылка на GitHub репозиторий
    :param state: какие issues возвращать: all, opened, closed
    :param sort: по какому полю сортировать: created, updated, closed
    :param direction: направление сортировки: по убыванию, по возрастанию
    :return: ссылка для обращения в GitHub API в данные pull requests
    """
    repo = _extract_gh_repo(url)
    return f"{_GH_BASE}/{repo}/pulls?state={state}&sort={sort}&direction={direction}"


def _fetch_github_items(api_url: str) -> list[dict]:
    """

    Делает запрос в GitHub API и возвращает полученный результат.
    При ошибке или пустом ответе возвращает []

    :param api_url: ссылка для обращения в GitHub API: commits, issues или pulls
    :return: данные, полученные с API
    """
    headers = {"Accept": "application/vnd.github+json"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"

    try:
        response = requests.get(url=api_url, headers=headers, timeout=20)
        response.raise_for_status()
    except requests.exceptions.RequestException:
        logger.exception("github_api_request_failed", url=api_url)
        return []

    items = response.json()
    if not isinstance(items, list):
        return []
    return items


def fetch_github_commits_state(
    url: str, last_creation_date: int | None = None
) -> list[dict]:
    """
    Получает из _fetch_github_items данные о новых коммитах, преобразует и возвращает их
    :param url: ссылка на GitHub API в commits
    :param last_creation_date: дата последнего коммита, хранящаяся в БД, формат Unix timestamp
    :return: список с данными о новых коммитах в репозитории
    """
    api_url = gh_commits_url(url)
    items = _fetch_github_items(api_url)

    new_commits = []
    for item in items:
        created_at = iso_to_timestamp(item["commit"]["author"]["date"])
        if last_creation_date is not None and (created_at <= last_creation_date):
            break
        new_commits.append(
            {
                "author": item["commit"]["author"]["name"],
                "created_at": created_at,
                "message": item["commit"]["message"],
                "url": item["html_url"],
            }
        )
    logger.info(f"new_commits: {new_commits}")
    return new_commits


def fetch_github_issues_state(
    url: str,
    last_created_date: int | None = None,
    last_closed_date: int | None = None,
) -> dict:
    """
    Собирает полученные данные по новым открытым и закрытым issues в один словарь
    :param url:
    :param last_created_date: дата открытия последнего issue, хранящаяся в БД
    :param last_closed_date: дата закрытия последнего issue, хранящаяся в БД
    :return: словарь с новыми открытыми и закрытыми issues
    """
    return {
        "opened": _fetch_opened_issues(url, last_created_date),
        "closed": _fetch_closed_issues(url, last_closed_date),
    }


def _fetch_opened_issues(url: str, last_created_date: int | None) -> list[dict]:
    """
    Получает из _fetch_github_items данные о новых созданных issues в репозитории
    :param url: ссылка на GitHub API в issues
    :param last_created_date: дата открытия последнего issue, хранящаяся в БД
    :return: список с данными о новых открытых issues в репозитории
    """
    api_url = gh_issues_url(url, state="all", sort="created")
    items = _fetch_github_items(api_url)

    result = []
    for item in items:
        if "pull_request" in item:
            continue
        created_at = iso_to_timestamp(item["created_at"])
        if last_created_date is not None and created_at <= last_created_date:
            break
        result.append(_issue_to_dict(item))
    return result


def _fetch_closed_issues(url: str, last_closed_date: int | None) -> list[dict]:
    """
    Получает из _fetch_github_items данные о новых закрытых issues в репозитории
    :param url: ссылка на GitHub API в issues
    :param last_closed_date: дата закрытия последнего issue, хранящаяся в БД
    :return: список с данными о новых закрытых issues в репозитории
    """
    api_url = gh_issues_url(url, state="closed", sort="updated")
    items = _fetch_github_items(api_url)

    result = []
    for item in items:
        if "pull_request" in item:
            continue
        if item["closed_at"] is None:
            continue
        closed_at = iso_to_timestamp(item["closed_at"])
        if last_closed_date is not None and closed_at <= last_closed_date:
            break
        result.append(_issue_to_dict(item))
    return result


def _issue_to_dict(item: dict) -> dict:
    """
    Преобразует голую json-строку из API в аккуратный словарь с нужными данными по issues
    :param item: голая json-строка из API
    :return: словарь с данными по issues
    """
    return {
        "number": item["number"],
        "title": item["title"],
        "author": item["user"]["login"],
        "created_at": iso_to_timestamp(item["created_at"]),
        "closed_at": iso_to_timestamp(item["closed_at"]),
        "state": item["state"],
        "url": item["html_url"],
    }


def fetch_github_pulls_state(
    url: str,
    last_created_date: int | None = None,
    last_merged_date: int | None = None,
    last_closed_date: int | None = None,
) -> dict:
    """
    Консолидирует информацию об opened/merged/closed pulls в единый словарь
    :param url:
    :param last_created_date:
    :param last_merged_date:
    :param last_closed_date:
    :return:
    """
    merged, closed = _fetch_closed_and_merged_pulls(
        url, last_merged_date, last_closed_date
    )
    return {
        "opened": _fetch_opened_pulls(url, last_created_date),
        "merged": merged,
        "closed": closed,
    }


def _fetch_opened_pulls(url: str, last_created_date: int | None) -> list[dict]:
    """
    Получает из _fetch_github_items данные о новых открытых pulls в репозитории
    :param url: ссылка на GitHub API в pulls
    :param last_created_date: дата открытия последнего pull request, хранящаяся в БД
    :return: список данных о новых открытых pulls в репозитории
    """
    api_url = gh_pulls_url(url, state="all", sort="created")
    items = _fetch_github_items(api_url)

    result = []
    for item in items:
        created_at = iso_to_timestamp(item["created_at"])
        if last_created_date is not None and created_at <= last_created_date:
            break
        result.append(_pull_to_dict(item))
    return result


def _fetch_closed_and_merged_pulls(
    url: str,
    last_merged_date: int | None,
    last_closed_date: int | None,
) -> tuple[list[dict], list[dict]]:
    """
    Получает из _fetch_github_items данные о новых закрытых или смердженных pulls в репозитории
    :param url: ссылка на GitHub API в pulls
    :param last_merged_date: дата мерджа последнего pull request, хранящаяся в БД
    :param last_closed_date: дата закрытия последнего pull request, хранящаяся в БД
    :return: два списка данных: с новыми закрытыми и новыми смердженными pulls
    """
    api_url = gh_pulls_url(url, state="closed", sort="updated")
    items = _fetch_github_items(api_url)

    merged = []
    closed = []
    for item in items:
        if item["merged_at"] is not None:
            merged_at = iso_to_timestamp(item["merged_at"])
            if last_merged_date is None or merged_at > last_merged_date:
                merged.append(_pull_to_dict(item))
        else:
            if item["closed_at"] is None:
                continue
            closed_at = iso_to_timestamp(item["closed_at"])
            if last_closed_date is None or closed_at > last_closed_date:
                closed.append(_pull_to_dict(item))

    return merged, closed


def _pull_to_dict(item: dict) -> dict:
    """
    Преобразует json-строку в аккуратный словарь данных о новых закрытых или смердженных pulls
    :param item: голая json-строка из API
    :return: словарь данных о новых закрытых или смердженных pulls
    """
    return {
        "number": item["number"],
        "title": item["title"],
        "author": item["user"]["login"],
        "created_at": iso_to_timestamp(item["created_at"]),
        "merged_at": iso_to_timestamp(item["merged_at"]),
        "closed_at": iso_to_timestamp(item["closed_at"]),
        "state": item["state"],
        "url": item["html_url"],
    }


def fetch_github_state(url: str, state: dict) -> dict:
    """
    Главная функция, консолидирующая все данные по новым событиям в репозитории (commits, issues и pulls) в единый словарь
    """
    return {
        "commits": fetch_github_commits_state(url, state.get("last_commit_date")),
        "issues": fetch_github_issues_state(
            url,
            state.get("last_issue_created_date"),
            state.get("last_issue_closed_date"),
        ),
        "pulls": fetch_github_pulls_state(
            url,
            state.get("last_pr_created_date"),
            state.get("last_pr_merged_date"),
            state.get("last_pr_closed_date"),
        ),
    }
