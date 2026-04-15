from src.telegram_bot.fsm.fsm_states import State
from src.config.settings import settings

import json
import redis as redis_lib

TTL_SECONDS = settings.redis_user_data_ttl

_STATE_KEY = "fsm:state:{chat_id}"
_DATA_KEY = "fsm:data:{chat_id}"


class FSMStorage:
    """
    Хранит состояние и временные данные пользователя во время диалога.
    """

    def __init__(self, redis_client: redis_lib.Redis) -> None:
        self._redis = redis_client

    def get_state(self, chat_id: int) -> str:
        value = self._redis.get(_STATE_KEY.format(chat_id=chat_id))
        return value if value is not None else State.NONE

    def set_state(self, chat_id: int, state: str) -> None:
        self._redis.set(
            _STATE_KEY.format(chat_id=chat_id),
            state,
            ex=TTL_SECONDS,
        )

    def get_data(self, chat_id: int) -> dict:
        raw = self._redis.get(_DATA_KEY.format(chat_id=chat_id))
        if raw is None:
            return {}
        return json.loads(raw)

    def set_data(self, chat_id: int, key: str, value) -> None:
        """Сохранить одно поле в данных пользователя."""
        data = self.get_data(chat_id)
        data[key] = value
        self._redis.set(
            _DATA_KEY.format(chat_id=chat_id),
            json.dumps(data, ensure_ascii=False),
            ex=TTL_SECONDS,
        )

    def reset(self, chat_id: int) -> None:
        """Сбросить состояние и данные - вызывается после завершения диалога."""
        self._redis.delete(
            _STATE_KEY.format(chat_id=chat_id),
            _DATA_KEY.format(chat_id=chat_id),
        )
