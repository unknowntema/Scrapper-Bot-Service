from src.telegram_bot.infrastructure.exceptions.scrapper_client_exceptions import (
    ScrapperUnavailableError,
    ScrapperBadRequestError,
    ScrapperUnexpectedResponseError,
    ChatAlreadyExistsError,
    ChatNotFoundError,
    ChatOrLinkNotFoundError,
    LinkAlreadyTrackedError,
)

import requests
from src.config.settings import settings
from src.config.logger_setup import logger


class ScrapperClient:

    def _request(
        self,
        method: str,
        url: str,
        extra_errors=None,
        **kwargs,
    ):

        try:
            response = requests.request(method, url, timeout=5, **kwargs)
        except requests.RequestException:
            raise ScrapperUnavailableError()

        if response.status_code == 200:
            return response

        if response.status_code == 400:
            raise ScrapperBadRequestError()

        if extra_errors and response.status_code in extra_errors:
            err_cls, err_args = extra_errors[response.status_code]
            raise err_cls(*err_args)

        raise ScrapperUnexpectedResponseError(response.status_code)

    def register_chat(self, chat_id: int) -> None:
        self._request(
            method="POST",
            url=f"{settings.scrapper_api_url}/tg-chat/{chat_id}",
            extra_errors={409: (ChatAlreadyExistsError, (chat_id,))},
        )
        logger.info("registration_succeeded")

    def delete_chat(self, chat_id: int) -> None:
        self._request(
            method="DELETE",
            url=f"{settings.scrapper_api_url}/tg-chat/{chat_id}",
            extra_errors={404: (ChatNotFoundError, (chat_id,))},
        )
        logger.info("chat_deleted")

    def check_chat(self, chat_id: int) -> None:
        self._request(
            method="GET",
            url=f"{settings.scrapper_api_url}/links",
            extra_errors={404: (ChatNotFoundError, (chat_id,))},
            headers={"Tg-Chat-Id": f"{chat_id}"},
            params={"tags": []},
        )

    def get_links(self, chat_id: int, data: dict):
        response = self._request(
            method="GET",
            url=f"{settings.scrapper_api_url}/links",
            extra_errors={404: (ChatNotFoundError, (chat_id,))},
            headers={"Tg-Chat-Id": f"{chat_id}"},
            params=data,
        )
        logger.info("get_links_succeeded")
        return response.json()

    def add_link(self, chat_id: int, data: dict[str, object]) -> None:
        self._request(
            method="POST",
            url=f"{settings.scrapper_api_url}/links",
            extra_errors={
                404: (ChatNotFoundError, (chat_id,)),
                409: (
                    LinkAlreadyTrackedError,
                    (str(data["link"]),),
                ),
            },
            json=data,
            headers={"Tg-Chat-Id": f"{chat_id}"},
        )
        logger.info("add_link_succeeded")

    def delete_link(self, chat_id: int, data: dict[str, object]) -> None:
        self._request(
            method="DELETE",
            url=f"{settings.scrapper_api_url}/links/",
            extra_errors={404: (ChatOrLinkNotFoundError, ())},
            headers={"Tg-Chat-Id": f"{chat_id}"},
            json=data,
        )
        logger.info("delete_link_succeeded")
