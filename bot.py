"""
Точка входа Telegram-бота для оформления заказа.

Запуск: python bot.py
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from handlers.order_handler import router as order_router
from patterns.singleton import BotConfig

# ─── Настройка логирования (через Singleton конфигурацию) ────────────────────
config = BotConfig()
logging.basicConfig(
    level=logging.getLevelName(config.log_level),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    logger.info("Запуск бота «Оформление заказа»")

    bot = Bot(token=config.bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(order_router)

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
