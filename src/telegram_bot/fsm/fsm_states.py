from enum import StrEnum


class State(StrEnum):
    NONE = "NONE"
    WAITING_URL_ADD = "WAITING_URL_ADD"
    WAITING_URL_DELETE = "WAITING_URL_DELETE"
    WAITING_TAGS = "WAITING_TAGS"
