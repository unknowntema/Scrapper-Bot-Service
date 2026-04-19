"""
Основная логика, вызываемая в handlers.py
"""

from src.telegram_bot.messages import MESSAGES
from src.telegram_bot.infrastructure.exceptions.scrapper_client_exceptions import (
    ChatNotFoundError,
    ScrapperUnexpectedResponseError,
    ScrapperUnavailableError,
    ScrapperBadRequestError,
    LinkAlreadyTrackedError,
    ChatOrLinkNotFoundError,
    ChatAlreadyExistsError,
)
from src.telegram_bot.fsm.fsm_states import State
from src.telegram_bot.keyboards import keyboard
from src.telegram_bot.handlers.handler_utils import (
    handle_scrapper_error,
    send_message_and_reset,
    send_message,
    is_valid_link,
    _format_links_text,
    get_link_type,
)
from telebot.types import ReplyKeyboardRemove
from src.telegram_bot.handlers.handler_context import HandlerContext


def handle_start(ctx: HandlerContext, message):

    chat_id = message.chat.id
    try:
        ctx.scrapper_client.register_chat(chat_id)
        send_message(
            ctx, chat_id, MESSAGES["start"], reply_markup=ReplyKeyboardRemove()
        )

    except ChatAlreadyExistsError:
        send_message(ctx, chat_id, MESSAGES["start"])

    except (
        ScrapperBadRequestError,
        ScrapperUnexpectedResponseError,
        ScrapperUnavailableError,
    ) as e:
        handle_scrapper_error(ctx, message.chat.id, e)


def handle_cancel(ctx: HandlerContext, message):
    send_message_and_reset(
        ctx, message.chat.id, MESSAGES["cancel"], reply_markup=ReplyKeyboardRemove()
    )


def handle_help(ctx: HandlerContext, message):
    send_message(
        ctx, message.chat.id, MESSAGES["help"], reply_markup=ReplyKeyboardRemove()
    )


def handle_unknown_command(ctx: HandlerContext, message):
    send_message(ctx, message.chat.id, MESSAGES["unknown_command"])


def handle_track(ctx: HandlerContext, message):
    """
    1 этап добавления ссылки

    Срабатывает по команде /track.
    Проверяет наличие чата и устанавливает следующее состояние
    """
    chat_id = message.chat.id

    try:

        ctx.scrapper_client.check_chat(chat_id)

        ctx.fsm.reset(chat_id)
        send_message(
            ctx,
            message.chat.id,
            MESSAGES["add_new_link"],
            reply_markup=ReplyKeyboardRemove(),
        )
        ctx.fsm.set_state(chat_id, State.WAITING_URL_ADD)

    except (
        ChatNotFoundError,
        ScrapperBadRequestError,
        ScrapperUnexpectedResponseError,
        ScrapperUnavailableError,
    ) as e:
        handle_scrapper_error(ctx, chat_id, e)


def handle_track_url_input(ctx: HandlerContext, message):
    """
    Срабатывает на состояние ожидания ссылки WAITING_URL_ADD

    Проверяет, что отправлена валидная ссылка и
    устанавливает состояние ожидания ввода тегов WAITING_TAGS
    """
    text = message.text.strip()

    if len(text.split()) == 1:
        if is_valid_link(text):
            try:
                get_link_type(text)
            except ValueError:
                send_message(ctx, message.chat.id, MESSAGES["unsupported_link"])
                return
            ctx.fsm.set_state(message.chat.id, State.WAITING_TAGS)
            ctx.fsm.set_data(message.chat.id, "link", text)

            send_message(
                ctx, message.chat.id, MESSAGES["add_tags"], reply_markup=keyboard
            )
        else:
            ctx.logger.info("user_sent_invalid_link")
            send_message(
                ctx,
                message.chat.id,
                MESSAGES["invalid_link"],
            )
    else:
        ctx.logger.info("user_sent_multiple_values_instead_of_single_url")
        send_message(
            ctx,
            message.chat.id,
            MESSAGES["send_only_link"],
        )


def handle_track_tags_input(ctx: HandlerContext, message):
    """
    Срабатывает на состояние ожидания ссылки WAITING_TAGS

    Принимает теги, собирает пакет данных и отправляет данные (POST)
    """
    text = message.text.strip()

    if text == "Пропустить":
        ctx.logger.info("user_skipped_tags")
        ctx.fsm.set_data(message.chat.id, "tags", [])
    else:
        ctx.logger.info("user_added_tags")
        ctx.fsm.set_data(message.chat.id, "tags", text.split())

    user_data = ctx.fsm.get_data(message.chat.id)
    link_type = get_link_type(user_data["link"])
    data = {
        "link": user_data["link"],
        "link_type": link_type,
        "tags": user_data["tags"],
        "filters": [],
    }

    try:

        ctx.scrapper_client.add_link(message.chat.id, data)

        send_message_and_reset(
            ctx,
            message.chat.id,
            MESSAGES["successfully_tracked"],
            reply_markup=ReplyKeyboardRemove(),
        )

    except (
        ChatNotFoundError,
        LinkAlreadyTrackedError,
        ScrapperBadRequestError,
        ScrapperUnexpectedResponseError,
        ScrapperUnavailableError,
    ) as e:
        handle_scrapper_error(
            ctx, message.chat.id, e, reply_markup=ReplyKeyboardRemove()
        )


def handle_all_links(ctx: HandlerContext, message):
    """
    1 этап получения всех ссылок

    Проверяет, были ли введены теги и передает их в функцию handle_all_links_request
    """
    text_parts = message.text.split()
    if len(text_parts) == 1:
        data = {"tags": []}
        handle_all_links_request(ctx, message, data)
    elif len(text_parts) > 1:
        tags = text_parts[1:]
        data = {"tags": tags}
        handle_all_links_request(ctx, message, data)


def handle_all_links_request(ctx: HandlerContext, message, data):
    """
    2 этап получения всех ссылок
    """
    try:
        response = ctx.scrapper_client.get_links(message.chat.id, data)

        if response:
            text = _format_links_text(response)
            send_message(
                ctx, message.chat.id, f"Ваши отслеживаемые ссылки:\n\n{text}\n"
            )
        else:
            send_message(ctx, message.chat.id, MESSAGES["no_tracked_links"])

    except (
        ChatNotFoundError,
        ScrapperBadRequestError,
        ScrapperUnexpectedResponseError,
        ScrapperUnavailableError,
    ) as e:
        handle_scrapper_error(ctx, message.chat.id, e)


def handle_untrack_step1(ctx: HandlerContext, message):
    chat_id = message.chat.id
    try:

        ctx.scrapper_client.check_chat(chat_id)

        ctx.fsm.reset(chat_id)
        send_message(ctx, chat_id, MESSAGES["stop_link_tracking"])
        ctx.fsm.set_state(chat_id, State.WAITING_URL_DELETE)

    except (
        ChatNotFoundError,
        ScrapperBadRequestError,
        ScrapperUnexpectedResponseError,
        ScrapperUnavailableError,
    ) as e:
        handle_scrapper_error(ctx, message.chat.id, e)


def handle_untrack_step2(ctx: HandlerContext, message):
    text = message.text.strip()
    if len(text.split()) == 1:
        if is_valid_link(text):
            try:
                data = {"link": text}

                ctx.scrapper_client.delete_link(message.chat.id, data)

                send_message_and_reset(
                    ctx,
                    message.chat.id,
                    MESSAGES["link_deleted"],
                )

            except (
                ChatOrLinkNotFoundError,
                ScrapperBadRequestError,
                ScrapperUnexpectedResponseError,
                ScrapperUnavailableError,
            ) as e:
                handle_scrapper_error(ctx, message.chat.id, e)

        else:
            ctx.logger.info("user_sent_invalid_link")
            send_message(ctx, message.chat.id, MESSAGES["invalid_link"])
    else:
        ctx.logger.info("user_sent_multiple_values_instead_of_single_url")
        send_message(ctx, message.chat.id, MESSAGES["send_only_link"])
