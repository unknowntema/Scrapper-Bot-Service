class ScrapperClientError(Exception):
    pass


class ScrapperUnavailableError(ScrapperClientError):
    def __init__(self) -> None:
        super().__init__("Scrapper недоступен")


class ScrapperUnexpectedResponseError(ScrapperClientError):
    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(f"Неожиданный ответ Scrapper. Status code: {status_code}")


class ScrapperBadRequestError(ScrapperClientError):
    def __init__(self) -> None:
        super().__init__("Некорректный запрос к Scrapper")


class ChatAlreadyExistsError(ScrapperClientError):
    def __init__(self, chat_id: int) -> None:
        self.chat_id = chat_id
        super().__init__(f"Чат {chat_id} уже зарегистрирован")


class LinkAlreadyTrackedError(ScrapperClientError):
    def __init__(self, link: str) -> None:
        self.link = link
        super().__init__(f"Ссылка уже отслеживается: {link}")


class ChatNotFoundError(ScrapperClientError):
    def __init__(self, chat_id: int) -> None:
        self.chat_id = chat_id
        super().__init__(f"Чат {chat_id} не найден")


class ChatOrLinkNotFoundError(ScrapperClientError):
    def __init__(self) -> None:
        super().__init__(f"Чат не существует или ссылка не найдена")


