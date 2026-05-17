"""
patterns/builder.py
───────────────────
ПАТТЕРН: Строитель (Builder)

Назначение в проекте
--------------------
Объект заказа формируется пошагово через диалог с пользователем:
  1. Выбор товара
  2. Выбор типа доставки
  3. Ввод адреса (если доставка)
  4. Выбор способа оплаты
  5. Ввод промокода (опционально)

Каждый шаг — отдельный метод Строителя. Это:
  • Изолирует логику построения объекта от его представления;
  • Позволяет легко добавлять новые шаги (например, комментарий к заказу);
  • Делает код диалога чистым — каждый хендлер вызывает один метод builder'а.

Структура
---------
  Order          — итоговый продукт (dataclass)
  OrderBuilder   — абстрактный строитель (интерфейс)
  ConcreteOrderBuilder — конкретная реализация
  OrderDirector  — режиссёр, задающий порядок шагов для быстрого создания
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


# ══════════════════════════════════════════════════════════════
#  ПРОДУКТ
# ══════════════════════════════════════════════════════════════

@dataclass
class Order:
    """
    Сложный объект заказа, создаваемый Строителем.
    Содержит все необходимые данные для его обработки.
    """
    product_name: str = ""
    product_price: float = 0.0
    delivery_type: str = ""        # "delivery" | "pickup"
    address: str = ""
    payment_method: str = ""       # "card" | "cash" | "online"
    promo_code: Optional[str] = None
    discount: float = 0.0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    # ── Вычисляемые свойства ──────────────────────────────────

    @property
    def total_price(self) -> float:
        """Итоговая сумма с учётом скидки."""
        return max(0.0, self.product_price - self.discount)

    def to_dict(self) -> dict:
        return {
            "product_name": self.product_name,
            "product_price": self.product_price,
            "delivery_type": self.delivery_type,
            "address": self.address,
            "payment_method": self.payment_method,
            "promo_code": self.promo_code,
            "discount": self.discount,
            "total_price": self.total_price,
            "created_at": self.created_at,
        }

    def __str__(self) -> str:
        from patterns.singleton import BotConfig
        currency = BotConfig().currency
        lines = [
            f"🛍 *Товар:* {self.product_name}",
            f"💰 *Цена:* {self.product_price:.0f} {currency}",
            f"🚚 *Доставка:* {'Курьер' if self.delivery_type == 'delivery' else 'Самовывоз'}",
        ]
        if self.address:
            lines.append(f"📍 *Адрес:* {self.address}")
        lines.append(f"💳 *Оплата:* {self._payment_label()}")
        if self.promo_code:
            lines.append(f"🎟 *Промокод:* {self.promo_code} (-{self.discount:.0f} {currency})")
        lines.append(f"✅ *Итого:* {self.total_price:.0f} {currency}")
        return "\n".join(lines)

    def _payment_label(self) -> str:
        labels = {"card": "Банковская карта", "cash": "Наличные", "online": "Онлайн-оплата"}
        return labels.get(self.payment_method, self.payment_method)


# ══════════════════════════════════════════════════════════════
#  АБСТРАКТНЫЙ СТРОИТЕЛЬ
# ══════════════════════════════════════════════════════════════

class OrderBuilder(ABC):
    """
    Интерфейс строителя заказа.
    Определяет контракт шагов, не привязываясь к реализации.
    """

    @abstractmethod
    def set_product(self, name: str, price: float) -> "OrderBuilder":
        ...

    @abstractmethod
    def set_delivery_type(self, delivery_type: str) -> "OrderBuilder":
        ...

    @abstractmethod
    def set_address(self, address: str) -> "OrderBuilder":
        ...

    @abstractmethod
    def set_payment_method(self, method: str) -> "OrderBuilder":
        ...

    @abstractmethod
    def apply_promo_code(self, code: str) -> "OrderBuilder":
        ...

    @abstractmethod
    def build(self) -> Order:
        """Возвращает готовый объект заказа."""
        ...


# ══════════════════════════════════════════════════════════════
#  КОНКРЕТНЫЙ СТРОИТЕЛЬ
# ══════════════════════════════════════════════════════════════

# Словарь промокодов: код -> скидка в рублях/тенге
PROMO_CODES: dict[str, float] = {
    "DROP10": 5000.0,
    "SUPREME": 8500.0,
    "HYPEBEAST": 3000.0,
}


class ConcreteOrderBuilder(OrderBuilder):
    """
    Конкретная реализация строителя заказа.
    Хранит промежуточное состояние и реализует все шаги построения.
    """

    def __init__(self) -> None:
        self._order = Order()

    def set_product(self, name: str, price: float) -> "ConcreteOrderBuilder":
        self._order.product_name = name
        self._order.product_price = price
        return self  # Метод возвращает self для поддержки цепочки вызовов

    def set_delivery_type(self, delivery_type: str) -> "ConcreteOrderBuilder":
        self._order.delivery_type = delivery_type
        return self

    def set_address(self, address: str) -> "ConcreteOrderBuilder":
        self._order.address = address
        return self

    def set_payment_method(self, method: str) -> "ConcreteOrderBuilder":
        self._order.payment_method = method
        return self

    def apply_promo_code(self, code: str) -> "ConcreteOrderBuilder":
        code_upper = code.strip().upper()
        if code_upper in PROMO_CODES:
            self._order.promo_code = code_upper
            self._order.discount = PROMO_CODES[code_upper]
        return self

    def build(self) -> Order:
        """Финализирует и возвращает объект заказа."""
        order = self._order
        # Сбрасываем внутренний объект, чтобы builder был готов к повторному использованию
        self._order = Order()
        return order


# ══════════════════════════════════════════════════════════════
#  ДИРЕКТОР (опционально)
# ══════════════════════════════════════════════════════════════

class OrderDirector:
    """
    Режиссёр управляет порядком шагов строителя.
    Используется для создания «стандартных» конфигураций заказа
    (например, быстрый заказ самовывоза с картой без промокода).
    """

    def __init__(self, builder: OrderBuilder) -> None:
        self._builder = builder

    def make_quick_pickup_order(self, product_name: str, price: float) -> Order:
        """Быстрый заказ: самовывоз + оплата картой, без промокода."""
        return (
            self._builder
            .set_product(product_name, price)
            .set_delivery_type("pickup")
            .set_address("Пункт выдачи")
            .set_payment_method("card")
            .build()
        )
