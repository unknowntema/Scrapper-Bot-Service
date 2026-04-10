from src.app.handlers.handlers import handle_help, handle_start, handle_unknown_command
from types import SimpleNamespace
from unittest.mock import Mock

from src.app.messages import MESSAGES


def test_handle_help():
    bot = Mock()
    logger = Mock()

    message = SimpleNamespace(
        chat=SimpleNamespace(id=111), from_user=SimpleNamespace(id=222)
    )

    handle_help(bot, logger, message)

    logger.info.assert_called_once_with("command_help", user_id=222)
    bot.send_message.assert_called_once_with(111, MESSAGES["help"])


def test_handle_start():
    bot = Mock()
    logger = Mock()

    message = SimpleNamespace(
        chat=SimpleNamespace(id=111), from_user=SimpleNamespace(id=222)
    )

    handle_start(bot, logger, message)

    logger.info.assert_called_once_with("command_start", user_id=222)
    bot.send_message.assert_called_once_with(111, MESSAGES["start"])


def test_handle_unknown_command():
    bot = Mock()
    logger = Mock()

    message = SimpleNamespace(
        chat=SimpleNamespace(id=111), from_user=SimpleNamespace(id=222)
    )

    handle_unknown_command(bot, logger, message)

    logger.info.assert_called_once_with("unknown_command", user_id=222)
    bot.send_message.assert_called_once_with(111, MESSAGES["unknown_command"])
