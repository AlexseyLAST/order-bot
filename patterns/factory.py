"""
patterns/factory.py
───────────────────
ПАТТЕРН: Абстрактная Фабрика (Abstract Factory)

Назначение в проекте
--------------------
В системе заказов есть две независимые иерархии объектов:

  1. Обработчики заказов (OrderHandler):
       • DeliveryOrderHandler  — обрабатывает заказы с курьерской доставкой
       • PickupOrderHandler    — обрабатывает самовывоз

  2. Уведомления (Notification):
       • DeliveryNotification  — текст уведомления с адресом доставки
       • PickupNotification    — текст уведомления с инструкцией самовывоза

Абстрактная Фабрика гарантирует, что для типа «доставка» создаётся
согласованная пара (DeliveryOrderHandler + DeliveryNotification),
а не разнородная комбинация.

Это критично: нельзя использовать PickupNotification вместе с
DeliveryOrderHandler — логика не совпадёт.

Структура
---------
  Notification          — абстрактный продукт #1
  DeliveryNotification  — конкретный продукт #1A
  PickupNotification    — конкретный продукт #1B

  OrderHandler          — абстрактный продукт #2
  DeliveryOrderHandler  — конкретный продукт #2A
  PickupOrderHandler    — конкретный продукт #2B

  OrderFactory          — абстрактная фабрика
  DeliveryOrderFactory  — конкретная фабрика A (доставка)
  PickupOrderFactory    — конкретная фабрика B (самовывоз)

  get_order_factory()   — функция-фасад для получения нужной фабрики
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Literal

from patterns.builder import Order


# ══════════════════════════════════════════════════════════════
#  АБСТРАКТНЫЕ ПРОДУКТЫ
# ══════════════════════════════════════════════════════════════

class Notification(ABC):
    """Абстрактное уведомление о заказе."""

    @abstractmethod
    def get_confirmation_message(self, order: Order, order_id: int) -> str:
        """Возвращает текст подтверждения заказа для пользователя."""
        ...

    @abstractmethod
    def get_status_message(self, order_id: int) -> str:
        """Возвращает текст статуса заказа."""
        ...


class OrderProcessor(ABC):
    """Абстрактный обработчик заказа (бизнес-логика)."""

    @abstractmethod
    def process(self, order: Order) -> dict:
        """Обрабатывает заказ и возвращает расширенные данные."""
        ...

    @abstractmethod
    def validate(self, order: Order) -> tuple[bool, str]:
        """Валидирует заказ. Возвращает (успех, сообщение_об_ошибке)."""
        ...


# ══════════════════════════════════════════════════════════════
#  КОНКРЕТНЫЕ ПРОДУКТЫ: ДОСТАВКА
# ══════════════════════════════════════════════════════════════

class DeliveryNotification(Notification):
    """Уведомление для заказов с курьерской доставкой."""

    def get_confirmation_message(self, order: Order, order_id: int) -> str:
        return (
            f"✅ *Заказ #{order_id} оформлен!*\n\n"
            f"{order}\n\n"
            f"🚚 Курьер доставит ваш заказ по адресу:\n"
            f"`{order.address}`\n\n"
            f"⏱ Ожидаемое время доставки: *30–60 минут*\n"
            f"📞 Курьер позвонит за 15 минут до прибытия."
        )

    def get_status_message(self, order_id: int) -> str:
        return f"📦 Заказ #{order_id}: *В пути* 🚚"


class DeliveryOrderProcessor(OrderProcessor):
    """Обработчик заказов с курьерской доставкой."""

    DELIVERY_FEE = 500.0  # Стоимость доставки

    def validate(self, order: Order) -> tuple[bool, str]:
        if not order.address or len(order.address) < 5:
            return False, "Укажите корректный адрес доставки (минимум 5 символов)."
        return True, ""

    def process(self, order: Order) -> dict:
        data = order.to_dict()
        data["delivery_fee"] = self.DELIVERY_FEE
        data["estimated_time"] = "30–60 минут"
        data["order_type"] = "delivery"
        return data


# ══════════════════════════════════════════════════════════════
#  КОНКРЕТНЫЕ ПРОДУКТЫ: САМОВЫВОЗ
# ══════════════════════════════════════════════════════════════

class PickupNotification(Notification):
    """Уведомление для заказов с самовывозом."""

    PICKUP_ADDRESS = "ул. Абая 52, ТЦ «Мега», павильон 14"

    def get_confirmation_message(self, order: Order, order_id: int) -> str:
        return (
            f"✅ *Заказ #{order_id} оформлен!*\n\n"
            f"{order}\n\n"
            f"🏪 Заберите заказ по адресу:\n"
            f"`{self.PICKUP_ADDRESS}`\n\n"
            f"⏱ Готовность через: *15–20 минут*\n"
            f"🔑 Назовите кассиру номер заказа: *#{order_id}*"
        )

    def get_status_message(self, order_id: int) -> str:
        return f"📦 Заказ #{order_id}: *Готовится* 👨‍🍳"


class PickupOrderProcessor(OrderProcessor):
    """Обработчик заказов с самовывозом."""

    def validate(self, order: Order) -> tuple[bool, str]:
        # Самовывоз не требует адреса — всегда валиден
        return True, ""

    def process(self, order: Order) -> dict:
        data = order.to_dict()
        data["delivery_fee"] = 0.0
        data["estimated_time"] = "15–20 минут"
        data["order_type"] = "pickup"
        data["pickup_address"] = PickupNotification.PICKUP_ADDRESS
        return data


# ══════════════════════════════════════════════════════════════
#  АБСТРАКТНАЯ ФАБРИКА
# ══════════════════════════════════════════════════════════════

class OrderFactory(ABC):
    """
    Абстрактная фабрика — интерфейс для создания семейства
    согласованных объектов (процессор + уведомление).
    """

    @abstractmethod
    def create_processor(self) -> OrderProcessor:
        """Создаёт обработчик заказа."""
        ...

    @abstractmethod
    def create_notification(self) -> Notification:
        """Создаёт генератор уведомлений."""
        ...


# ══════════════════════════════════════════════════════════════
#  КОНКРЕТНЫЕ ФАБРИКИ
# ══════════════════════════════════════════════════════════════

class DeliveryOrderFactory(OrderFactory):
    """Фабрика для заказов с курьерской доставкой."""

    def create_processor(self) -> DeliveryOrderProcessor:
        return DeliveryOrderProcessor()

    def create_notification(self) -> DeliveryNotification:
        return DeliveryNotification()


class PickupOrderFactory(OrderFactory):
    """Фабрика для заказов с самовывозом."""

    def create_processor(self) -> PickupOrderProcessor:
        return PickupOrderProcessor()

    def create_notification(self) -> PickupNotification:
        return PickupNotification()


# ══════════════════════════════════════════════════════════════
#  ФАСАД: функция получения фабрики
# ══════════════════════════════════════════════════════════════

DeliveryType = Literal["delivery", "pickup"]

_FACTORY_MAP: dict[str, type[OrderFactory]] = {
    "delivery": DeliveryOrderFactory,
    "pickup": PickupOrderFactory,
}


def get_order_factory(delivery_type: DeliveryType) -> OrderFactory:
    """
    Фасад над фабриками: возвращает нужную фабрику по типу доставки.

    Пример:
        factory = get_order_factory("delivery")
        processor = factory.create_processor()
        notification = factory.create_notification()
    """
    factory_class = _FACTORY_MAP.get(delivery_type)
    if factory_class is None:
        raise ValueError(f"Неизвестный тип доставки: {delivery_type!r}")
    return factory_class()
