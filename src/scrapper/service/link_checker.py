"""
Проверка типа ссылки --> преобразование в нужный для API формат --> запрос последнего состояния ссылки
"""

import requests
from src.config.settings import settings


def get_link_type(url: str) -> str:
    if "github.com" in str(url):
        return "github"
    if "stackoverflow.com" in str(url):
        return "stackoverflow"
    raise ValueError("Unsupported link")


def convert_github_url_to_api(url: str) -> str:
    base = "https://github.com/"
    path = str(url).replace(base, "")
    return f"https://api.github.com/repos/{path}/commits"


def convert_stackoverflow_url_to_api(url: str) -> str:
    base = "https://stackoverflow.com/questions/"
    issue_id = str(url).replace(base, "").split("/")[0]
    return f"https://api.stackexchange.com/2.3/questions/{issue_id}?site=stackoverflow"


def fetch_current_state(url: str) -> str:
    link_type = get_link_type(str(url))

    if link_type == "github":
        return fetch_github_state(str(url))

    elif link_type == "stackoverflow":
        return fetch_stackoverflow_state(str(url))

    else:
        raise ValueError("Unsupported link type")


def fetch_github_state(url: str) -> str:
    api_url = convert_github_url_to_api(str(url))

    headers = {}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"

    response = requests.get(url=api_url, headers=headers, timeout=20)

    if response.status_code != 200:
        raise ValueError(f"GitHub API error: {response.status_code}")

    data = response.json()

    if not isinstance(data, list) or not data:
        raise ValueError("Unexpected GitHub API response")

    return data[0]["commit"]["committer"]["date"]


def fetch_stackoverflow_state(url: str) -> str:
    api_url = convert_stackoverflow_url_to_api(str(url))

    response = requests.get(url=api_url, timeout=20)

    if response.status_code != 200:
        raise ValueError(f"Stackoverflow API error: {response.status_code}")

    data = response.json()

    if not isinstance(data, dict) or not data.get("items"):
        raise ValueError("Unexpected Stackoverflow API response")

    return str(data["items"][0]["last_activity_date"])

