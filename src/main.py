from logger import logger
from config import settings
from app.handlers import register_handlers
from telebot.types import BotCommand
import telebot

TOKEN = settings.bot_token

commands = [
    BotCommand("start", "Запуск бота"),
    BotCommand("help", "Список всех команд")]

bot = telebot.TeleBot(TOKEN)
bot.set_my_commands(commands)

register_handlers(bot, logger)

if __name__ == "__main__":
    bot.infinity_polling()