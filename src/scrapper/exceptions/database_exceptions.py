class DatabaseError(Exception):
    pass


class ChatNotFoundError(DatabaseError):
    def __init__(self, chat_id: int):
        self.chat_id = chat_id
        super().__init__(f"Чат {chat_id} не найден")


class LinkAlreadyTrackedError(DatabaseError):
    def __init__(self, link: str):
        self.link = link
        super().__init__(f"Ссылка {link} уже отслеживается")
