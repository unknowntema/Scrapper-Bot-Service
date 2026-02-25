from .service import MESSAGES

COMMANDS = {"start", "help"}


"""
Логика вынесена из handler-ов для упрощения написания тестов
"""


def handle_start(bot, logger, message):
    logger.info("command_start", user_id=message.from_user.id)
    bot.send_message(message.chat.id, MESSAGES["start"])


def handle_help(bot, logger, message):
    logger.info("command_help", user_id=message.from_user.id)
    bot.send_message(message.chat.id, MESSAGES["help"])


def handle_unknown_command(bot, logger, message):
    logger.info("unknown_command", user_id=message.from_user.id)
    bot.send_message(message.chat.id, MESSAGES["unknown_command"])


def register_handlers(bot, logger):

    @bot.message_handler(commands=["start"])
    def start(message):
        handle_start(bot, logger, message)

    @bot.message_handler(commands=["help"])
    def help(message):
        handle_help(bot, logger, message)

    @bot.message_handler(
        func=lambda message: message.text
        and message.text.startswith("/")
        and message.text[1:] not in COMMANDS
    )
    def unknown_command(message):
        handle_unknown_command(bot, logger, message)
