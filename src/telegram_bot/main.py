from src.config.logger_setup import logger
from src.config.settings import settings
from telebot.types import BotCommand
import telebot
import time

from src.redis.redis_client import redis_user_data
from src.telegram_bot.fsm.fsm import FSMStorage
from src.telegram_bot.handlers.handlers import register_handlers
from fastapi import FastAPI

from src.telegram_bot.infrastructure.scrapper_client import ScrapperClient
from src.telegram_bot.schemas import UpdatesRequest


bot_app = FastAPI(title="TGBot API", version="1.0.0")

commands = [
    BotCommand("start", "Запуск бота"),
    BotCommand("help", "Список всех команд"),
    BotCommand("track", "Начать отслеживание ссылки"),
    BotCommand("list", "Все отслеживаемые ссылки"),
    BotCommand("untrack", "Прекратить отслеживание ссылки"),
    BotCommand("cancel", "Отменить действие"),
]

bot = telebot.TeleBot(settings.bot_token)
scrapper_client = ScrapperClient()
fsm = FSMStorage(redis_user_data)


@bot_app.post("/updates", status_code=201)
def get_updates(request_body: UpdatesRequest):
    chat_id = request_body.chat_id
    if request_body.updated_links:
        text = "\n".join(request_body.updated_links)
        bot.send_message(chat_id, "Обнаружено изменение по ссылке:\n" "\n" f"{text}")


def main():
    token = settings.bot_token
    if not token:
        logger.critical("Bot token not set")
        return 1

    try:
        bot.set_my_commands(commands)
        register_handlers(bot, logger, scrapper_client, fsm)
    except Exception:
        logger.exception("Failed during bot initialization")
        return 1

    while True:
        try:
            logger.info("Bot polling started")
            bot.infinity_polling(timeout=30)
        except Exception:
            logger.exception("Polling crashed, restarting in 5 sec...")
            time.sleep(5)


if __name__ == "__main__":
    raise SystemExit(main())
