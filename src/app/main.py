from src.app.logger import logger
from src.app.config import settings
from telebot.types import BotCommand
import telebot
import time
from src.app.handlers import register_handlers
from fastapi import FastAPI
from src.scrapper.schemas import UpdatesRequest


bot_app = FastAPI(title="TGBot API", version="1.0.0")

commands = [
    BotCommand("start", "Запуск бота"),
    BotCommand("help", "Список всех команд"),
    BotCommand("track", "Начать отслеживание ссылки"),
    BotCommand("list", "Все отслеживаемые ссылки"),
    BotCommand("untrack", "Прекратить отслеживание ссылки"),
    BotCommand("check", "Проверить изменения по ссылкам")
]

bot = telebot.TeleBot(settings.bot_token)

@bot_app.post("/updates", status_code=201)
def get_updates(request_body: UpdatesRequest):
    chat_id = request_body.chat_id
    if not request_body.updated_links:
        bot.send_message(chat_id, "Новых изменений не обнаружено")
    else:
        text = "\n".join(request_body.updated_links)
        bot.send_message(chat_id, "Обнаружены изменения по ссылкам:\n"
                                  "\n"
                                  f"{text}")

def main():
    token = settings.bot_token
    if not token:
        logger.exception("BOT_TOKEN is empty")
        return 1

    try:
        bot.set_my_commands(commands)
        register_handlers(bot, logger)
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
