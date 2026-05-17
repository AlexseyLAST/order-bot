"""
patterns/singleton.py
─────────────────────
ПАТТЕРН: Одиночка (Singleton)

Назначение в проекте
--------------------
Конфигурация бота должна существовать в единственном экземпляре на протяжении
всего жизненного цикла приложения. Паттерн гарантирует, что сколько бы раз
BotConfig() ни вызывалась — возвращается один и тот же объект.

Так же через Singleton управляется In-Memory «база данных» заказов:
единая точка хранения состояния всего приложения без глобальных переменных.

Реализация через __new__
------------------------
Наиболее идиоматичный Python-способ: переопределяем __new__, чтобы при
создании второго экземпляра вернуть уже существующий.
"""

import os
import logging
from typing import Any

logger = logging.getLogger(__name__)


class _SingletonMeta(type):
    """Мета-класс, реализующий логику Singleton для любого класса-потомка."""

    _instances: dict[type, Any] = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
            logger.debug("Singleton: создан новый экземпляр %s", cls.__name__)
        else:
            logger.debug("Singleton: возвращён существующий экземпляр %s", cls.__name__)
        return cls._instances[cls]


class BotConfig(metaclass=_SingletonMeta):
    """
    Единственный экземпляр конфигурации бота.

    Читает токен из переменной окружения BOT_TOKEN или использует
    заглушку для демонстрации (не для продакшена).
    """

    def __init__(self) -> None:
        # __init__ вызывается только один раз благодаря мета-классу
        if hasattr(self, "_initialized"):
            return
        self._initialized = True

        self.bot_token: str = os.getenv("BOT_TOKEN", "YOUR_TOKEN_HERE")
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO")
        self.currency: str = os.getenv("CURRENCY", "₸")
        self.support_username: str = os.getenv("SUPPORT_USERNAME", "@support")

        logger.info("BotConfig инициализирован (токен: %s...)", self.bot_token[:8])

    def __repr__(self) -> str:
        return (
            f"BotConfig(log_level={self.log_level!r}, "
            f"currency={self.currency!r})"
        )


class OrderDatabase(metaclass=_SingletonMeta):
    """
    In-Memory хранилище заказов — единая точка доступа к данным.

    В реальном проекте здесь был бы пул соединений к PostgreSQL/SQLite,
    но для демонстрации паттернов используем словарь в памяти.
    """

    def __init__(self) -> None:
        if hasattr(self, "_initialized"):
            return
        self._initialized = True

        # user_id -> список словарей-заказов
        self._orders: dict[int, list[dict]] = {}
        self._next_id: int = 1
        logger.info("OrderDatabase инициализирована")

    def save_order(self, user_id: int, order_data: dict) -> int:
        """Сохраняет заказ и возвращает его ID."""
        order_id = self._next_id
        self._next_id += 1
        order_data["id"] = order_id

        self._orders.setdefault(user_id, []).append(order_data)
        logger.info("Заказ #%d сохранён для пользователя %d", order_id, user_id)
        return order_id

    def get_user_orders(self, user_id: int) -> list[dict]:
        """Возвращает все заказы пользователя."""
        return self._orders.get(user_id, [])
