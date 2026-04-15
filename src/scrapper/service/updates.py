import requests
from src.config.logger_setup import logger
from src.scrapper.schemas import LinkRow
from src.scrapper.service.database import DatabaseService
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


def check_link_update(item: LinkRow, db: DatabaseService) -> bool:
    try:
        old_state = item.last_state
        new_state = fetch_current_state(item.link)

        if old_state is None:
            db.update_link_state(item.subscription_id, new_state)
            return False

        if new_state != old_state:
            db.update_link_state(item.subscription_id, new_state)
            return True

        return False

    except Exception:
        raise ValueError("Unsupported link type")


def check_all_links(chat_id: int, db: DatabaseService) -> list[str]:
    data = db.get_all_links(int(chat_id), tags=[])
    if not data:
        return []

    updated_links = []

    seen = set()
    for item in data:
        if item.link in seen:
            continue
        seen.add(item.link)
        try:
            result = check_link_update(item, db)
            if result:
                updated_links.append(item.link)
        except Exception:
            logger.exception("failed_to_check_link", url=item.link)
            continue
    return updated_links
