from .service import start_text, help_text, unknown_command_text

def register_handlers(bot, logger):

    @bot.message_handler(commands=['start'])
    def start(message):
        logger.info(
            "command_start",
            user_id = message.from_user.id
        )
        bot.send_message(message.chat.id, start_text())

    @bot.message_handler(commands=['help'])
    def help(message):
        logger.info(
            "help",
            user_id=message.from_user.id
        )
        bot.send_message(message.chat.id, help_text())

    @bot.message_handler(func=lambda message: message.text.startswith('/') and message.text[1:] not in ['start', 'help'])
    def unknown_command(message):
        logger.info(
            "unknown_command",
            user_id=message.from_user.id
        )
        bot.send_message(message.chat.id, unknown_command_text())
