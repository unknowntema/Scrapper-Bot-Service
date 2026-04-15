from dataclasses import dataclass
import structlog
import telebot
from src.telegram_bot.infrastructure.scrapper_client import ScrapperClient
from src.telegram_bot.fsm.fsm import FSMStorage


@dataclass
class HandlerContext:
    bot: telebot.TeleBot
    logger: structlog.stdlib.BoundLogger
    scrapper_client: ScrapperClient
    fsm: FSMStorage
