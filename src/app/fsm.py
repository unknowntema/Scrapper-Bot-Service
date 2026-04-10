class State(str):
    NONE = "NONE"
    WAITING_URL_ADD = 'WAITING_URL_ADD'
    WAITING_URL_DELETE = 'WAITING_URL_DELETE'
    WAITING_TAGS = "WAITING_TAGS"

class FSMStorage:
    """
    Хранит состояние и временные данные пользователя во время диалога.
    """
    def __init__(self):
        self._states: dict[int, str] = {}
        self._data: dict[int, dict] = {}

    def get_state(self, chat_id: int) -> str:
        return self._states.get(chat_id, State.NONE)

    def set_state(self, chat_id: int, state: str) -> None:
        self._states[chat_id] = state

    def get_data(self, chat_id: int) -> dict:
        return self._data.get(chat_id, {})

    def set_data(self, chat_id: int, key: str, value) -> None:
        """Сохранить одно поле в данных пользователя"""
        self._data.setdefault(chat_id, {})
        self._data[chat_id][key] = value

    def reset(self, chat_id: int) -> None:
        """Сбросить состояние и данные - вызывается после завершения диалога"""
        self._states.pop(chat_id, None)
        self._data.pop(chat_id, None)

