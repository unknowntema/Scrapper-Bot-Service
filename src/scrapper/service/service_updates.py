import requests
from src.scrapper.service.service_database import DatabaseService
from src.app.logger import logger

db = DatabaseService()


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


def fetch_current_state(url: str) -> str:
    link_type = get_link_type(str(url))

    if link_type == "github":
        return fetch_github_state(str(url))

    raise ValueError("Unsupported link type")


def fetch_github_state(url: str) -> str:
    api_url = convert_github_url_to_api(str(url))

    response = requests.get(url=api_url, timeout=20)
    if response.status_code != 200:
        raise ValueError("GitHub API error")

    data = response.json()
    if not data:
        raise ValueError("GitHub repository is empty")

    return data[0]["commit"]["committer"]["date"]


def check_link_update(item: dict) -> bool:
    old_state = item["last_state"]
    new_state = fetch_current_state(item["url"])

    if old_state is None:
        db.update_link_state(item["id"], new_state)
        return False

    if new_state != old_state:
        db.update_link_state(item["id"], new_state)
        return True

    return False


def check_all_links(chat_id: int) -> list[str]:
    logger.info("Before getting all links")
    data = db.get_all_links(int(chat_id), tags=[])
    logger.info("After getting all links")
    if not data:
        return []

    updated_links = []

    for item in data:
        logger.info("Before check link update")
        result = check_link_update(item)
        logger.info("After check link update")
        if result:
            updated_links.append(item["url"])

    return updated_links