from pydantic import ValidationError


from src.app.service import MESSAGES
import requests
from src.app.config import settings
from src.scrapper.schemas import CheckLink
from src.app.fsm import State, set_state, reset_state, get_state, user_data
from src.scrapper.service import check_all_links

COMMANDS = {"start", "help", "track", "list", "cancel", "untrack", "check"}



"""
Логика вынесена из handler-ов для упрощения написания тестов
"""


def handle_start(bot, logger, message):
    logger.info("command_start", user_id=message.from_user.id)

    chat_id = message.chat.id
    try:
        response = requests.post(url=f'{settings.api_url}/tg-chat/{chat_id}', timeout=5)
        if response.status_code not in (200, 409):
            logger.error(
                "chat_registration_failed",
                status_code=response.status_code,
                response_text=response.text)

    except requests.RequestException as e:
        logger.error("backend_unavailable", error=str(e))

    bot.send_message(message.chat.id, MESSAGES["start"])


def handle_help(bot, logger, message):
    logger.info("command_help", user_id=message.from_user.id)
    bot.send_message(message.chat.id, MESSAGES["help"])


def handle_unknown_command(bot, logger, message):
    logger.info("unknown_command", user_id=message.from_user.id)
    bot.send_message(message.chat.id, MESSAGES["unknown_command"])

def handle_track_step1(bot, logger, message): #отправляем /track
    try:
        response = requests.get(url=f"{settings.api_url}/links", headers={"Tg-Chat-Id": f"{message.chat.id}"})
        if response.status_code == 404:
            bot.send_message(message.chat.id, "Кажется, Ваш чат не зарегистрирован. Чтобы зарегистрироваться, отправьте /start")
        elif response.status_code == 200:
            logger.info("command_track", user_id=message.from_user.id)
            reset_state(message.chat.id)
            set_state(message.chat.id, State.WAITING_URL_ADD)
            bot.send_message(message.chat.id, "Отправьте ссылку для отслеживания")
        else:
            bot.send_message(message.chat.id, "Произошла ошибка")
    except requests.RequestException as e:
        logger.error("backend_unavailable", error=str(e))


def handle_track_step2(bot, logger, message): #отправляем ссылку и теги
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
                logger.info("user_sent_url", user_id=message.from_user.id)
                try:
                    response_get = requests.get(url=f"{settings.api_url}/links", headers={"Tg-Chat-Id": f"{message.chat.id}"})
                    if text in [l["url"] for l in response_get.json()["links"]]:
                        bot.send_message(message.chat.id, "Данная ссылка уже отслеживается")
                        reset_state(message.chat.id)
                    else:
                        set_state(message.chat.id, State.WAITING_TAGS)
                        user_data.setdefault(message.chat.id, {})
                        user_data[message.chat.id]["link"] = text
                        bot.send_message(message.chat.id,
                                         "Отправьте теги для данной ссылки через пробел (опционально). Отправьте 0 если не хотите устанавливать теги")
                except requests.RequestException as e:
                    logger.error("backend_unavailable", error=str(e))
            else:
                logger.info("user_sent_invalid_url", user_id=message.from_user.id)
                bot.send_message(message.chat.id, "Некорректный url, проверьте ссылку и отправьте ее еще раз")
        else:
            bot.send_message(message.chat.id, "Пожалуйста, отправьте только ссылку")
    elif state == State.WAITING_TAGS:
        if text.strip() == "0":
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
                logger.info("added_new_url")
                bot.send_message(message.chat.id, "Ссылка успешно отслеживается!")
                reset_state(message.chat.id)
                user_data.clear()
            except requests.RequestException as e:
                logger.error("backend_unavailable", error=str(e))

        else:
            logger.info("user_sent_tags", user_id=message.from_user.id)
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
                logger.info("added_new_url")
                bot.send_message(message.chat.id, "Ссылка успешно отслеживается!")
                reset_state(message.chat.id)
                user_data.clear()
            except requests.RequestException as e:
                logger.error("backend_unavailable", error=str(e))

def handle_all_links(bot, logger, message):
    logger.info("command_list", user_id=message.from_user.id)
    try:
        response = requests.get(url=f"{settings.api_url}/links", headers={"Tg-Chat-Id": f"{message.chat.id}"})
        links = [l["url"] for l in response.json()["links"]]
        if len(links) == 0:
            bot.send_message(message.chat.id, "У Вас нет отслеживаемых ссылок.\n"
                                          "\n"
                                          "Чтобы начать отслеживать воспользуйтесь командой\n/track")
        else:
            text = "\n".join(links)
            bot.send_message(message.chat.id, "Ваши отслеживаемые ссылки:\n"
                                              f"{text}")
    except requests.RequestException as e:
        logger.error("backend_unavailable", error=str(e))


def handle_untrack_step1(bot, logger, message):
    try:
        response = requests.get(url=f"{settings.api_url}/links", headers={"Tg-Chat-Id": f"{message.chat.id}"})
        if response.status_code == 404:
            bot.send_message(message.chat.id,
                             "Кажется, Ваш чат не зарегистрирован. Чтобы зарегистрироваться, отправьте /start")
        elif response.status_code == 200:
            logger.info("untrack_command", user_id=message.from_user.id)
            reset_state(message.chat.id)
            set_state(message.chat.id, State.WAITING_URL_DELETE)
            bot.send_message(message.chat.id, "Отправьте ссылку, для которой хотите прекратить отслеживание")
        else:
            bot.send_message(message.chat.id, "Произошла ошибка")
    except requests.RequestException as e:
        logger.error("backend_unavailable", error=str(e))

def handle_untrack_step2(bot, logger, message):
    text = message.text.strip()
    if len(text.split()) == 1:
        try:
            CheckLink(link=text)
            is_valid = True
        except ValidationError:
            is_valid = False
        if is_valid:
            logger.info("user_sent_url")
            try:
                data = {
                    "link": f"{text}"
                }
                response = requests.delete(url=f"{settings.api_url}/links",
                                           headers={"Tg-Chat-Id": f"{message.chat.id}"},
                                           json=data)
                if response.status_code == 200:
                    bot.send_message(message.chat.id, "Успешно удалена ссылка")
                elif response.status_code == 404:
                    bot.send_message(message.chat.id, "Ссылка для удаления не найдена")
                else:
                    bot.send_message(message.chat.id, "Произошла ошибка")
                reset_state(message.chat.id)

            except requests.RequestException as e:
                logger.error("backend_unavailable", error=str(e))
    else:
        bot.send_message(message.chat.id, "Пожалуйста, отправьте только ссылку, которую хотите прекратить отслеживать")



def register_handlers(bot, logger):

    @bot.message_handler(commands=["start", "cancel"])
    def start(message):
        handle_start(bot, logger, message)

    @bot.message_handler(commands=["help"])
    def help(message):
        handle_help(bot, logger, message)

    @bot.message_handler(commands=["track"])
    def track0(message):
        handle_track_step1(bot, logger, message)

    @bot.message_handler(func=lambda m: get_state(m.chat.id) in (State.WAITING_URL_ADD, State.WAITING_TAGS))
    def track1(message):
        handle_track_step2(bot, logger, message)

    @bot.message_handler(commands=["untrack"])
    def untrack0(message):
        handle_untrack_step1(bot, logger, message)

    @bot.message_handler(func=lambda m: get_state(m.chat.id) == State.WAITING_URL_DELETE)
    def untrack1(message):
        handle_untrack_step2(bot, logger, message)



    @bot.message_handler(commands=["list"])
    def all_links(message):
        handle_all_links(bot, logger, message)

    @bot.message_handler(
        func=lambda message: message.text
        and message.text.startswith("/")
        and message.text[1:] not in COMMANDS
    )
    def unknown_command(message):
        handle_unknown_command(bot, logger, message)


    @bot.message_handler(commands=["check"])
    def check_updates(message):
        chat_id = message.chat.id
        updated_links = check_all_links(chat_id)
        data = {"chat_id": chat_id,
                "updated_links": updated_links}
        response = requests.post(url=f"{settings.bot_api_url}/updates", json=data, timeout=10)




