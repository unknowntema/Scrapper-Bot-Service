from dataclasses import dataclass
import structlog
import telebot
from src.infrastructure.adapters.scrapper.scrapper_client import ScrapperClient
from src.app.fsm import FSMStorage

@dataclass
class HandlerContext:
    bot: telebot.TeleBot
    logger: structlog.stdlib.BoundLogger
    scrapper_client: ScrapperClient
    fsm: FSMStorage