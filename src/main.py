from logger import logger
from src.config import settings
from telebot.types import BotCommand
import telebot
import time
from app.handlers import register_handlers


commands = [
    BotCommand("start", "Запуск бота"),
    BotCommand("help", "Список всех команд"),
]


def main():
    token = settings.bot_token
    if not token:
        logger.exception("BOT_TOKEN is empty")
        return 1

    try:
        bot = telebot.TeleBot(token)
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
