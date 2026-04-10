"""
Основная логика, вызываемая в handlers.py
"""

from src.app.messages import MESSAGES
from src.infrastructure.exceptions.scrapper_exceptions import (
    ChatNotFoundError,
    ScrapperUnexpectedResponseError,
    ScrapperUnavailableError,
    ScrapperBadRequestError,
    LinkAlreadyTrackedError,
    ChatOrLinkNotFoundError, ChatAlreadyExistsError
)
from src.app.fsm import State
from src.app.skip_keyboard_markup import keyboard
from src.app.handlers.handler_utils import (
    handle_scrapper_error,
    send_message_and_reset,
    send_message,
    is_valid_link,
)
from telebot.types import ReplyKeyboardRemove
from src.app.handlers.handler_context import HandlerContext





def handle_start(ctx: HandlerContext, message):

    chat_id = message.chat.id
    try:
        ctx.scrapper_client.register_chat(chat_id)
        send_message(ctx, chat_id, MESSAGES["start"], reply_markup=ReplyKeyboardRemove())

    except ChatAlreadyExistsError:
        send_message(ctx, chat_id, MESSAGES["start"])

    except (
            ScrapperBadRequestError,
            ScrapperUnexpectedResponseError,
            ScrapperUnavailableError
    ) as e:
        handle_scrapper_error(ctx, message.chat.id, e)


def handle_cancel(ctx: HandlerContext, message):
    send_message_and_reset(
        ctx,
        message.chat.id,
        MESSAGES["cancel"],
        reply_markup=ReplyKeyboardRemove()
    )


def handle_help(ctx: HandlerContext, message):
    send_message(
        ctx,
        message.chat.id,
        MESSAGES["help"],
        reply_markup=ReplyKeyboardRemove()
    )


def handle_unknown_command(ctx: HandlerContext, message):
    send_message(
        ctx,
        message.chat.id,
        MESSAGES["unknown_command"]
    )


def handle_track_step1(ctx: HandlerContext, message):
    """
    1 этап добавления ссылки

    Срабатывает по команде /track.
    Проверяет наличие чата и устанавливает следующее состояние
    """
    chat_id = message.chat.id

    try:
        data = {"tags": []}

        ctx.scrapper_client.get_links(chat_id, data)

        ctx.fsm.reset(chat_id)
        send_message(
            ctx,
            message.chat.id,
            MESSAGES["add_new_link"],
            reply_markup=ReplyKeyboardRemove()
        )
        ctx.fsm.set_state(chat_id, State.WAITING_URL_ADD)

    except (
        ChatNotFoundError,
        ScrapperBadRequestError,
        ScrapperUnexpectedResponseError,
        ScrapperUnavailableError
    ) as e:
        handle_scrapper_error(ctx, chat_id, e)



def handle_track_step2(ctx: HandlerContext, message):
    """
    2 этап добавления ссылки

    Срабатывает на состояние WAITING_URL_ADD или WAITING_TAGS
    """

    state = ctx.fsm.get_state(message.chat.id)
    text = message.text.strip()
    if state == State.WAITING_URL_ADD:
        if len(text.split()) == 1:
            if is_valid_link(text):
                ctx.fsm.set_state(message.chat.id, State.WAITING_TAGS)
                ctx.fsm.set_data(message.chat.id, "link", text)

                send_message(
                    ctx,
                    message.chat.id,
                    MESSAGES["add_tags"],
                    reply_markup=keyboard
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

    elif state == State.WAITING_TAGS:

        if text == "Пропустить":
            ctx.logger.info("user_skipped_tags")
            ctx.fsm.set_data(message.chat.id, "tags", [])
        else:
            ctx.logger.info("user_added_tags")
            ctx.fsm.set_data(message.chat.id, "tags", text.split())

        user_data = ctx.fsm.get_data(message.chat.id)
        data = {
            "link": user_data["link"],
            "tags": user_data["tags"],
            "filters": []
        }


        try:

            ctx.scrapper_client.add_link(message.chat.id, data)

            send_message_and_reset(
                ctx,
                message.chat.id,
                MESSAGES["successfully_tracked"],
                reply_markup=ReplyKeyboardRemove()
            )

        except (
            ChatNotFoundError,
            LinkAlreadyTrackedError,
            ScrapperBadRequestError,
            ScrapperUnexpectedResponseError,
            ScrapperUnavailableError
        ) as e:
            handle_scrapper_error(ctx, message.chat.id, e, reply_markup=ReplyKeyboardRemove())


def handle_all_links_request(ctx: HandlerContext, message, data):
    try:
        response = ctx.scrapper_client.get_links(message.chat.id, data)

        links_plus_tags = {}

        for item in response:
            url = item["url"]
            tag = item["tag_name"]

            if url not in links_plus_tags:
                links_plus_tags[url] = []
            if tag is not None:
                links_plus_tags[url].append(tag)

        if links_plus_tags:
            text = ""
            for link, tags in links_plus_tags.items():
                if not tags:
                    text += f"{link}\n\n"
                else:
                    tags_text = ", ".join(tags)
                    text += f"{link}. Теги: {tags_text}\n\n"

            send_message(
                ctx,
                message.chat.id,
                f"Ваши отслеживаемые ссылки:\n\n{text}\n"
            )

        else:
            send_message(
                ctx,
                message.chat.id,
                MESSAGES["no_tracked_links"]
            )
    except (
        ChatNotFoundError,
        ScrapperBadRequestError,
        ScrapperUnexpectedResponseError,
        ScrapperUnavailableError
    ) as e:
        handle_scrapper_error(ctx, message.chat.id, e)


def handle_all_links(ctx: HandlerContext, message):
    text_parts = message.text.split()
    if len(text_parts) == 1:
        data = {"tags": []}
        handle_all_links_request(ctx, message, data)
    elif len(text_parts) > 1:
        tags = text_parts[1:]
        data = {"tags": tags}
        handle_all_links_request(ctx, message, data)


def handle_untrack_step1(ctx: HandlerContext, message):
    data = {"tags": []}
    chat_id = message.chat.id
    try:

        ctx.scrapper_client.get_links(chat_id, data)

        ctx.fsm.reset(chat_id)
        send_message(
            ctx,
            chat_id,
            MESSAGES["stop_link_tracking"],
        )
        ctx.fsm.set_state(chat_id, State.WAITING_URL_DELETE)

    except (
        ChatNotFoundError,
        ScrapperBadRequestError,
        ScrapperUnexpectedResponseError,
        ScrapperUnavailableError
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
                ScrapperUnavailableError
            ) as e:
                handle_scrapper_error(ctx, message.chat.id, e)

        else:
            ctx.logger.info("user_sent_invalid_link")
            send_message(
                ctx,
                message.chat.id,
                MESSAGES["invalid_link"]
            )
    else:
        ctx.logger.info("user_sent_multiple_values_instead_of_single_url")
        send_message(
            ctx,
            message.chat.id,
            MESSAGES["send_only_link"]
        )
