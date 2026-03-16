import requests
from src.redis.rediska import redis_user
import json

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

def fetch_current_state(url: str) -> dict:
    link_type = get_link_type(str(url))

    if link_type == "github":
        return fetch_github_state(str(url))

    raise ValueError("Unsupported link type")


def fetch_github_state(url: str) -> dict:
    api_url = convert_github_url_to_api(str(url))

    response = requests.get(url=api_url, timeout=20)
    if response.status_code != 200:
        raise ValueError("GitHub API error")

    data = response.json()

    return {"last_commit": data[0]["commit"]["committer"]["date"]}

def check_link_update(item):
        old_state = item["last_state"]
        new_state = fetch_current_state(item["link"])

        if old_state == '':
            item["last_state"] = new_state
            old_state = new_state
            return False

        if new_state != old_state:
            item["last_state"] = new_state
            return True

        return False


def check_all_links(chat_id):
    redis_request = redis_user.get(str(chat_id))
    if redis_request is None:
        return []

    redis_data = json.loads(redis_request)
    updated_links = []

    for item in redis_data:
        result = check_link_update(item)
        if result:
            updated_links.append(item["link"])
    redis_user.set(str(chat_id), json.dumps(redis_data))
    return updated_links

