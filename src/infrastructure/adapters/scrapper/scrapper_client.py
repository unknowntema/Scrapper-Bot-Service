from src.infrastructure.exceptions.scrapper_exceptions import (
    ScrapperUnavailableError,
    ScrapperBadRequestError,
    ScrapperUnexpectedResponseError,
    ChatAlreadyExistsError,
    ChatNotFoundError,
    ChatOrLinkNotFoundError,
    LinkAlreadyTrackedError
)

import requests
from src.config.settings import settings
from src.config.logger_setup import logger



class ScrapperClient:

    def register_chat(self, chat_id: int) -> None:
        try:
            response = requests.post(
                url=f'{settings.scrapper_api_url}/tg-chat/{chat_id}',
                timeout=5
            )

            match response.status_code:
                case 200:
                    logger.info("registration_succeeded", status_code=response.status_code)
                    return
                case 400:
                    logger.error("register_bad_request", status_code=response.status_code)
                    raise ScrapperBadRequestError()
                case 409:
                    logger.warning("register_chat_already_exists", status_code=response.status_code)
                    raise ChatAlreadyExistsError(chat_id)
                case _:
                    logger.error("register_unexpected_response", status_code=response.status_code)
                    raise ScrapperUnexpectedResponseError(response.status_code)

        except requests.RequestException:
            logger.exception("register_request_failed")
            raise ScrapperUnavailableError()


    def delete_chat(self, chat_id: int) -> None:
        try:
            response = requests.delete(
                    url=f'{settings.scrapper_api_url}/tg-chat/{chat_id}',
                    timeout=5
                )

            match response.status_code:
                case 200:
                    logger.info("chat_deleted", status_code=response.status_code)
                    return
                case 400:
                    logger.error("delete_chat_bad_request", status_code=response.status_code)
                    raise ScrapperBadRequestError()
                case 404:
                    logger.warning("delete_chat_not_found", status_code=response.status_code)
                    raise ChatNotFoundError(chat_id)
                case _:
                    logger.error("delete_chat_unexpected_response", status_code=response.status_code)
                    raise ScrapperUnexpectedResponseError(response.status_code)

        except requests.RequestException:
            logger.exception("delete_chat_request_failed")
            raise ScrapperUnavailableError()

    def get_links(self, chat_id: int, data: dict):
        try:
            response = requests.get(
                url=f"{settings.scrapper_api_url}/links",
                headers={"Tg-Chat-Id": f"{chat_id}"},
                timeout=5,
                params=data
            )
            match response.status_code:
                case 200:
                    logger.info("get_links_succeeded", status_code=response.status_code)
                    return response.json()
                case 400:
                    logger.error("get_links_bad_request", status_code=response.status_code)
                    raise ScrapperBadRequestError()
                case 404:
                    logger.warning("get_links_chat_not_found", status_code=response.status_code)
                    raise ChatNotFoundError(chat_id)
                case _:
                    logger.error("get_links_unexpected_response", status_code=response.status_code)
                    raise ScrapperUnexpectedResponseError(response.status_code)

        except requests.RequestException:
            logger.exception("get_links_request_failed")
            raise ScrapperUnavailableError()


    def add_link(self, chat_id: int, data: dict[str, object]) -> None:
        try:
            response = requests.post(
                url=f'{settings.scrapper_api_url}/links',
                json=data,
                headers={"Tg-Chat-Id": f"{chat_id}"},
                timeout=5
            )

            match response.status_code:
                case 200:
                    logger.info("add_link_succeeded", link=data["link"], status_code=response.status_code)
                    return
                case 400:
                    logger.error("add_link_bad_request", link=data["link"], status_code=response.status_code)
                    raise ScrapperBadRequestError()
                case 404:
                    logger.warning("add_link_chat_not_found", link=data["link"], status_code=response.status_code)
                    raise ChatNotFoundError(chat_id)
                case 409:
                    logger.warning("add_link_already_exists", link=data["link"], status_code=response.status_code)
                    raise LinkAlreadyTrackedError(str(data["link"]))
                case _:
                    logger.error("add_link_unexpected_response", link=data["link"], status_code=response.status_code)
                    raise ScrapperUnexpectedResponseError(response.status_code)

        except requests.RequestException:
            logger.exception("add_link_request_failed", link=data["link"])
            raise ScrapperUnavailableError()

    def delete_link(self, chat_id: int, data: dict[str, object]) -> None:
        try:
            response = requests.delete(
                url=f"{settings.scrapper_api_url}/links",
                headers={"Tg-Chat-Id": f"{chat_id}"},
                json=data,
                timeout=5
            )

            match response.status_code:
                case 200:
                    logger.info("delete_link_succeeded", link=data["link"], status_code=response.status_code)
                    return
                case 400:
                    logger.error("delete_link_bad_request", link=data["link"], status_code=response.status_code)
                    raise ScrapperBadRequestError()
                case 404:
                    logger.warning("delete_link_not_found", link=data["link"], status_code=response.status_code)
                    raise ChatOrLinkNotFoundError()
                case _:
                    logger.error("delete_link_unexpected_response", link=data["link"], status_code=response.status_code)
                    raise ScrapperUnexpectedResponseError(response.status_code)

        except requests.RequestException:
            logger.exception("delete_link_request_failed", link=data["link"])
            raise ScrapperUnavailableError()



