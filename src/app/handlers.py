from pydantic import ValidationError
from telebot.types import ReplyKeyboardRemove

from src.app.service import MESSAGES
import requests
from src.config import settings
from src.scrapper.schemas import CheckLink
from src.app.fsm import State, set_state, reset_state, get_state, user_data
from src.app.skip_keyboard_markup import keyboard
import structlog

COMMANDS = {"start", "help", "track", "list", "cancel", "untrack"}


def handle_start(bot, logger, message):
    logger.info("func 'handle_start'")

    chat_id = message.chat.id
    try:
        response = requests.post(url=f'{settings.api_url}/tg-chat/{chat_id}', timeout=5)

        if response.status_code in (200, 201):
            logger.info("POST request status 201: chat was registered")

        elif response.status_code == 409:
            logger.warning(
                "POST request status 409: chat already registered",
                status_code=response.status_code,
                response_text=response.json().get("detail")
            )

        else:
            logger.error(
                f"POST request status {response.status_code}: error",
                status_code=response.status_code,
                response_text=response.json().get("detail"))

    except requests.RequestException:
        logger.exception("POST request FAILED")

    bot.send_message(message.chat.id, MESSAGES["start"])
    logger.info("Bot sent message")

def handle_cancel(bot, logger, message):
    logger.info("func 'handle_cancel'")
    reset_state(message.chat.id)
    user_data.pop(message.chat.id, None)
    bot.send_message(message.chat.id, "Действие отменено")
    logger.info("Bot sent message")

def handle_help(bot, logger, message):
    logger.info("func 'handle_help'")
    bot.send_message(message.chat.id, MESSAGES["help"])
    logger.info("Bot sent message")


def handle_unknown_command(bot, logger, message):
    logger.info("func 'handle_unknown_command'")
    bot.send_message(message.chat.id, MESSAGES["unknown_command"])
    logger.info("Bot sent message")

def handle_track_step1(bot, logger, message):
    logger.info("func 'handle_track_step1'")
    try:
        response = requests.get(
            url=f"{settings.api_url}/links",
            headers={"Tg-Chat-Id": f"{message.chat.id}"},
            timeout=5
        )
        if response.status_code == 404:
            logger.warning("GET request status 404: chat is not registered")
            bot.send_message(message.chat.id, "Кажется, Ваш чат не зарегистрирован. Для регистрации выполните команду /start")
            reset_state(message.chat.id)
            logger.info("Bot sent message")
        elif response.status_code in (200, 201):
            logger.info("GET request status 200: got all links")
            reset_state(message.chat.id)
            set_state(message.chat.id, State.WAITING_URL_ADD)
            bot.send_message(message.chat.id, "Отправьте ссылку для отслеживания")
            logger.info("Bot sent message")
        else:
            logger.error(f"GET response status {response.status_code}", status_code=response.status_code, response_text=response.json().get("detail"))
            bot.send_message(message.chat.id, "Произошла ошибка")
            logger.info("Bot sent message")
    except requests.RequestException:
        logger.exception("GET request FAILED")


def handle_track_step2(bot, logger, message):
    logger.info("func 'handle_track_step2'")
    state = get_state(message.chat.id)
    text = message.text.strip()
    if state == State.WAITING_URL_ADD:
        if len(text.split()) == 1:
            try:
                CheckLink(link=text)
                is_valid = True
            except ValidationError:
                is_valid = False
            if is_valid:
                try:
                    response_get = requests.get(url=f"{settings.api_url}/links", headers={"Tg-Chat-Id": f"{message.chat.id}"})
                    if response_get.status_code in (200, 201):
                        logger.info("GET request status 200: got all links")
                        data = response_get.json()
                        if data:
                            if text in [item["url"] for item in data]:
                                logger.warning("link already tracked")
                                bot.send_message(message.chat.id, "Данная ссылка уже отслеживается. Отправьте ссылку, которая еще не отслеживается или нажмите /start для выхода")
                                logger.info("Bot sent message")
                            else:
                                set_state(message.chat.id, State.WAITING_TAGS)
                                user_data.setdefault(message.chat.id, {})
                                user_data[message.chat.id]["link"] = text
                                bot.send_message(message.chat.id,
                                         "Отправьте теги для данной ссылки через пробел", reply_markup=keyboard)
                                logger.info("Bot sent message")
                        else:
                            set_state(message.chat.id, State.WAITING_TAGS)
                            user_data.setdefault(message.chat.id, {})
                            user_data[message.chat.id]["link"] = text
                            bot.send_message(message.chat.id,
                                             "Отправьте теги для данной ссылки через пробел", reply_markup=keyboard)
                            logger.info("Bot sent message")
                    else:
                        logger.error(f"GET response status {response_get.status_code}", status_code=response_get.status_code, response_text=response_get.json().get("detail"))
                        bot.send_message(message.chat.id, "Произошла ошибка")
                        reset_state(message.chat.id)
                        logger.info("Bot sent message")
                except requests.RequestException:
                    logger.exception("GET request FAILED")
            else:
                logger.info("user sent invalid link")
                bot.send_message(message.chat.id, "Некорректный url, проверьте ссылку и отправьте ее еще раз. Используйте команду /cancel, чтобы вернутся назад")
                logger.info("Bot sent message")
        else:
            logger.info("user sent multiple values instead of single url")
            bot.send_message(message.chat.id, "Пожалуйста, отправьте только ссылку")
            logger.info("Bot sent message")
    elif state == State.WAITING_TAGS:
        if text == "Пропустить":
            logger.info("user skipped adding tags")
            user_data.setdefault(message.chat.id, {})
            user_data[message.chat.id].setdefault("tags", [])
            data = {
                "link": user_data[message.chat.id]["link"],
                "tags": user_data[message.chat.id]["tags"],
                "filters": []
            }
            try:
                response_post = requests.post(url=f'{settings.api_url}/links',
                                              json=data,
                                              headers={"Tg-Chat-Id": f"{message.chat.id}"})
                if response_post.status_code in (200, 201):
                    logger.info("POST response status 201: link added successfully")
                    bot.send_message(message.chat.id, "Ссылка успешно отслеживается!",
                                     reply_markup=ReplyKeyboardRemove())
                    logger.info("Bot sent message")
                    reset_state(message.chat.id)
                    user_data.pop(message.chat.id, None)
                else:
                    logger.error(f"POST request status {response_post.status_code}", status_code=response_post.status_code, response_text=response_post.json().get("detail"))
                    bot.send_message(message.chat.id, "Не удалось добавить ссылку, попробуйте повторить запрос чуть позже", reply_markup=ReplyKeyboardRemove())
                    logger.info("Bot sent message")
                    reset_state(message.chat.id)

            except requests.RequestException:
                logger.exception("POST request FAILED")

        else:
            logger.info("user sent tags")
            user_data.setdefault(message.chat.id, {})
            user_data[message.chat.id]["tags"] = text.split()
            data = {
                "link": user_data[message.chat.id]["link"],
                "tags": user_data[message.chat.id]["tags"],
                "filters": []
            }
            try:
                response_post = requests.post(url=f'{settings.api_url}/links',
                                              json=data,
                                              headers={"Tg-Chat-Id": f"{message.chat.id}"})
                if response_post.status_code in (200, 201):
                    logger.info("POST response status 201: link added successfully")
                    bot.send_message(message.chat.id, "Ссылка успешно отслеживается!",
                                     reply_markup=ReplyKeyboardRemove())
                    logger.info("Bot sent message")
                    reset_state(message.chat.id)
                    user_data.pop(message.chat.id, None)
                else:
                    logger.error(f"POST request status {response_post.status_code}",
                                 status_code=response_post.status_code,
                                 response_text=response_post.json().get("detail"))
                    bot.send_message(message.chat.id, "Не удалось добавить ссылку, попробуйте повторить запрос чуть позже", reply_markup=ReplyKeyboardRemove())
                    logger.info("Bot sent message")

            except requests.RequestException:
                logger.exception("POST request FAILED")
                bot.send_message(message.chat.id, "Не удалось добавить ссылку, попробуйте повторить запрос чуть позже",
                                 reply_markup=ReplyKeyboardRemove())
                logger.info("Bot sent message")
                reset_state(message.chat.id)


def handle_all_links_request(bot, logger, message, data):
    logger.info("func 'handle_all_links_request'")
    try:
        response = requests.get(
            url=f"{settings.api_url}/links",
            headers={"Tg-Chat-Id": f"{message.chat.id}"},
            timeout=5,
            params=data
        )

        if response.status_code == 404:
            logger.info("GET reqeust status 404: chat is not registered")
            bot.send_message(message.chat.id,
                             "Кажется, Ваш чат не зарегистрирован. Для регистрации выполните команду /start")
            return

        if response.status_code != 200:
            logger.error(f"GET reqeust status {response.status_code}: error", status_code=response.status_code, response_text=response.text)
            bot.send_message(message.chat.id, "Произошла ошибка, попробуйте повторить запрос чуть позже")
            return

        else:
            logger.info("GET reqeust status 200")
            response_data = response.json()
            links_plus_tags = {}

            for item in response_data:
                url = item["url"]
                tag = item["tag_name"]

                if url not in links_plus_tags:
                    links_plus_tags[url] = []

                links_plus_tags[url].append(tag)

            if links_plus_tags != {}:
                text = ""
                for link, tags in links_plus_tags.items():
                    if not(any(tags)):
                        text += f"{link}\n\n"
                    else:
                        tags_text = ", ".join(tags)
                        text += f"{link}. Теги: {tags_text}\n\n"
                bot.send_message(message.chat.id, f"Ваши отслеживаемые ссылки:\n\n{text}\n")
                logger.info("Bot sent message")
            else:
                bot.send_message(message.chat.id,
                                 "У Вас нет отслеживаемых ссылок.\n\nЧтобы начать отслеживать воспользуйтесь командой\n/track")
                logger.info("Bot sent message")

    except requests.RequestException:
        logger.exception("GET request FAILED")

def handle_all_links(bot, logger, message):
    logger.info("func 'handle_all_links'")
    text_parts = message.text.split()
    if len(text_parts) == 1:
        data = {"tags": []}
        handle_all_links_request(bot, logger, message, data)
    elif len(text_parts) > 1:
        tags = text_parts[1:]
        data = {"tags": [tags]}
        handle_all_links_request(bot, logger, message, data)



def handle_untrack_step1(bot, logger, message):
    logger.info("func 'handle_untrack_step1'")
    try:
        response = requests.get(
            url=f"{settings.api_url}/links",
            headers={"Tg-Chat-Id": f"{message.chat.id}"},
            timeout=5
        )
        if response.status_code == 404:
            logger.error("GET reqeust status 404: chat is not registered")
            bot.send_message(message.chat.id,
                             "Кажется, Ваш чат не зарегистрирован. Для регистрации выполните команду /start")
            logger.info("Bot sent message")
        elif response.status_code in (200, 201):
            logger.info("GET reqeust status 200")
            reset_state(message.chat.id)
            set_state(message.chat.id, State.WAITING_URL_DELETE)
            bot.send_message(message.chat.id, "Отправьте ссылку, для которой хотите прекратить отслеживание")
            logger.info("Bot sent message")
        else:
            logger.error(f"GET reqeust status {response.status_code}: error", status_code = response.status_code, response_text=response.text)
            bot.send_message(message.chat.id, "Произошла ошибка, попробуйте повторить запрос чуть позже")
            logger.info("Bot sent message")
    except requests.RequestException:
        logger.exception("GET request FAILED")

def handle_untrack_step2(bot, logger, message):
    logger.info("func 'handle_untrack_step2'")
    text = message.text.strip()
    if len(text.split()) == 1:
        try:
            CheckLink(link=text)
            is_valid = True
        except ValidationError:
            is_valid = False

        if is_valid:
            try:
                data = {"link": text}
                response = requests.delete(
                    url=f"{settings.api_url}/links",
                    headers={"Tg-Chat-Id": f"{message.chat.id}"},
                    json=data,
                    timeout=5
                )

                if response.status_code in (200, 201):
                    logger.info("DELETE reqeust status 200")
                    bot.send_message(message.chat.id, "Успешно удалена ссылка")
                    logger.info("Bot sent message")
                elif response.status_code == 404:
                    logger.warning("GET reqeust status 404: chat is not registered")
                    bot.send_message(message.chat.id, "Ссылка для удаления не найдена")
                    logger.info("Bot sent message")
                else:
                    logger.error(f"DELETE response status {response.status_code}: error", status_code = response.status_code, response_text=response.text)
                    bot.send_message(message.chat.id, "Произошла ошибка, попробуйте повторить запрос чуть позже")
                    logger.info("Bot sent message")

                reset_state(message.chat.id)
            except requests.RequestException:
                logger.exception("DELETE request FAILED")
        else:
            logger.info("user sent invalid link")
            bot.send_message(message.chat.id,
                             "Некорректный url, проверьте ссылку и отправьте ее еще раз. Используйте команду /cancel, чтобы вернутся назад")
            logger.info("Bot sent message")
    else:
        logger.info("user sent multiple values instead of single url")
        bot.send_message(message.chat.id, "Пожалуйста, отправьте только ссылку, которую хотите прекратить отслеживать")
        logger.info("Bot sent message")



def register_handlers(bot, logger):
    logger.info("func 'register_handlers'")

    @bot.message_handler(commands=["start"])
    def start(message):
        structlog.contextvars.bind_contextvars(
            chat_id=message.chat.id,
            user_id=message.from_user.id,
        )
        logger.info("command /start")
        handle_start(bot, logger, message)

    @bot.message_handler(commands=["cancel"])
    def cancel(message):
        logger.info("command /cancel")
        handle_cancel(bot, logger, message)

    @bot.message_handler(commands=["help"])
    def help(message):
        logger.info("command /help")
        handle_help(bot, logger, message)

    @bot.message_handler(commands=["track"])
    def track0(message):
        logger.info("command /track")
        handle_track_step1(bot, logger, message)

    @bot.message_handler(func=lambda m: get_state(m.chat.id) in (State.WAITING_URL_ADD, State.WAITING_TAGS))
    def track1(message):
        handle_track_step2(bot, logger, message)

    @bot.message_handler(commands=["untrack"])
    def untrack0(message):
        logger.info("command /untrack")
        handle_untrack_step1(bot, logger, message)

    @bot.message_handler(func=lambda m: get_state(m.chat.id) == State.WAITING_URL_DELETE)
    def untrack1(message):
        handle_untrack_step2(bot, logger, message)



    @bot.message_handler(commands=["list"])
    def all_links(message):
        logger.info("command /list")
        handle_all_links(bot, logger, message)

    @bot.message_handler(
        func=lambda message: message.text
        and message.text.startswith("/")
        and message.text[1:] not in COMMANDS
    )
    def unknown_command(message):
        handle_unknown_command(bot, logger, message)








