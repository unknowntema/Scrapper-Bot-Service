class State(str):
    NONE = "NONE"
    WAITING_URL_ADD = 'WAITING_URL_ADD'
    WAITING_URL_DELETE = 'WAITING_URL_DELETE'
    WAITING_TAGS = "WAITING_TAGS"

user_state: dict[int, str] = {}
user_data: dict[int, dict] = {}

USERS: dict[int, list[dict]] = {}

def get_state(chat_id: int) -> str:
    return user_state.get(chat_id, State.NONE)

def set_state(chat_id: int, state: str) -> None:
    user_state[chat_id] = state

def reset_state(chat_id: int) -> None:
    user_state.pop(chat_id, None)
    user_data.pop(chat_id, None)

def get_data(chat_id: int) -> dict:
    return user_data.get(chat_id, {})







