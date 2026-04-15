from src.telegram_bot.fsm.fsm import State, FSMStorage
from src.telegram_bot.handlers.handler_utils import bind_log_context

from src.telegram_bot.handlers.handler_functions import (
    handle_start,
    handle_help,
    handle_track,
    handle_untrack_step1,
    handle_track_url_input,
    handle_track_tags_input,
    handle_untrack_step2,
    handle_cancel,
    handle_unknown_command,
    handle_all_links,
)
from src.telegram_bot.handlers.handler_context import HandlerContext


COMMANDS = {"start", "help", "track", "list", "cancel", "untrack"}


def register_handlers(bot, logger, scrapper_client, fsm: FSMStorage):

    ctx = HandlerContext(
        bot=bot,
        logger=logger,
        scrapper_client=scrapper_client,
        fsm=fsm,
    )

    def with_logging(command_name, handler_func):
        def wrapper(message):
            bind_log_context(message)
            ctx.logger.info("command_received", command=command_name)
            handler_func(ctx, message)

        return wrapper

    bot.message_handler(commands=["start"])(with_logging("start", handle_start))
    bot.message_handler(commands=["cancel"])(with_logging("cancel", handle_cancel))
    bot.message_handler(commands=["help"])(with_logging("help", handle_help))
    bot.message_handler(commands=["track"])(with_logging("track", handle_track))
    bot.message_handler(commands=["list"])(with_logging("list", handle_all_links))
    bot.message_handler(commands=["untrack"])(
        with_logging("untrack", handle_untrack_step1)
    )

    bot.message_handler(
        func=lambda m: ctx.fsm.get_state(m.chat.id) == State.WAITING_URL_ADD
    )(lambda m: handle_track_url_input(ctx, m))

    bot.message_handler(
        func=lambda m: ctx.fsm.get_state(m.chat.id) == State.WAITING_TAGS
    )(lambda m: handle_track_tags_input(ctx, m))

    bot.message_handler(
        func=lambda m: ctx.fsm.get_state(m.chat.id) == State.WAITING_URL_DELETE
    )(lambda m: handle_untrack_step2(ctx, m))

    bot.message_handler(
        func=lambda m: m.text and m.text.startswith("/") and m.text[1:] not in COMMANDS
    )(with_logging("unknown", handle_unknown_command))
