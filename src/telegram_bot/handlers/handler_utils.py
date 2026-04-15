"""
Вспомогательные функции для handler_functions.py
"""

import structlog
from src.telegram_bot.messages import MESSAGES
from pydantic import ValidationError
from src.telegram_bot.infrastructure.exceptions.scrapper_client_exceptions import (
    ChatNotFoundError,
    ScrapperUnexpectedResponseError,
    ScrapperUnavailableError,
    ScrapperBadRequestError,
    LinkAlreadyTrackedError,
    ChatOrLinkNotFoundError,
)
from src.telegram_bot.schemas import CheckLink
from src.telegram_bot.handlers.handler_context import HandlerContext


def handle_scrapper_error(
    ctx: HandlerContext, chat_id: int, error: Exception, **kwargs
) -> None:
    """
    Отправляет пользователю разные текста в зависимости от ошибки
    """
    if isinstance(error, ScrapperBadRequestError):
        send_message_and_reset(ctx, chat_id, MESSAGES["bad_request"], **kwargs)
    elif isinstance(error, ScrapperUnexpectedResponseError):
        send_message_and_reset(ctx, chat_id, MESSAGES["unexpected_error"], **kwargs)
    elif isinstance(error, ScrapperUnavailableError):
        send_message_and_reset(ctx, chat_id, MESSAGES["service_unavailable"], **kwargs)
    elif isinstance(error, ChatNotFoundError):
        send_message_and_reset(ctx, chat_id, MESSAGES["chat_not_registered"], **kwargs)
    elif isinstance(error, LinkAlreadyTrackedError):
        send_message_and_reset(ctx, chat_id, MESSAGES["link_already_tracked"], **kwargs)
    elif isinstance(error, ChatOrLinkNotFoundError):
        send_message_and_reset(
            ctx, chat_id, MESSAGES["chat_or_link_not_found"], **kwargs
        )
    else:
        ctx.logger.exception("unhandled_scrapper_error", error=str(error))
        send_message_and_reset(ctx, chat_id, MESSAGES["unexpected_error"], **kwargs)


def send_message(ctx: HandlerContext, chat_id: int, text: str, **kwargs) -> None:
    """Отправка сообщения пользователю"""
    ctx.bot.send_message(chat_id, text, **kwargs)
    ctx.logger.info("message_sent", text=text)


def send_message_and_reset(
    ctx: HandlerContext, chat_id: int, text: str, **kwargs
) -> None:
    """Сброс состояния и отправка сообщения пользователю"""
    ctx.fsm.reset(chat_id)
    send_message(ctx, chat_id, text, **kwargs)


def is_valid_link(text: str) -> bool:
    """
    Валидация ссылки
    """
    try:
        CheckLink(link=text)
        return True
    except ValidationError:
        return False


def bind_log_context(message) -> None:
    """
    Сбрасываем и добавляем новый контекст: айди чата и юзера
    """
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        chat_id=message.chat.id,
        user_id=message.from_user.id,
    )


def _format_links_text(response: list) -> str:
    """
    Собирает сообщение для пользователя из полученных ссылок и тегов
    """
    text = ""
    for item in response:
        if not item["tags"]:
            text += f"{item['link']}\n\n"
        else:
            tags_text = ", ".join(item["tags"])
            text += f"{item['link']}. Теги: {tags_text}\n\n"
    return text


def get_link_type(url: str) -> str:
    """
    Проверяет, что URL является ссылкой на GitHub или StackOverflow
    """
    if "github.com" in str(url):
        return "github"
    if "stackoverflow.com" in str(url):
        return "stackoverflow"
    raise ValueError("Unsupported link")
