"""
demo.py — Автономная демонстрация паттернов без Telegram
─────────────────────────────────────────────────────────
Запуск: python demo.py

Позволяет убедиться в корректной работе всех трёх паттернов
без запуска бота и без токена.
"""

import sys
import os

# Добавляем корень проекта в путь, чтобы импорты работали
sys.path.insert(0, os.path.dirname(__file__))

# ─── Установка переменных окружения для демо ─────────────────
os.environ.setdefault("BOT_TOKEN", "DEMO_TOKEN_123")
os.environ.setdefault("CURRENCY", "₸")

from patterns.singleton import BotConfig, OrderDatabase
from patterns.builder import ConcreteOrderBuilder, OrderDirector, PROMO_CODES
from patterns.factory import get_order_factory


def separator(title: str) -> None:
    print(f"\n{'═' * 55}")
    print(f"  {title}")
    print('═' * 55)


def demo_singleton() -> None:
    separator("1. SINGLETON — BotConfig и OrderDatabase")

    config1 = BotConfig()
    config2 = BotConfig()

    print(f"\n  config1 is config2: {config1 is config2}")  # True
    print(f"  id(config1): {id(config1)}")
    print(f"  id(config2): {id(config2)}")
    print(f"  Конфигурация: {config1}")

    db1 = OrderDatabase()
    db2 = OrderDatabase()
    print(f"\n  db1 is db2: {db1 is db2}")                  # True


def demo_builder() -> None:
    separator("2. BUILDER — пошаговое создание заказа")

    builder = ConcreteOrderBuilder()

    print("\n  Шаг 1: set_product()")
    builder.set_product("Supreme Box Logo Hoodie FW24", 85000)

    print("  Шаг 2: set_delivery_type()")
    builder.set_delivery_type("delivery")

    print("  Шаг 3: set_address()")
    builder.set_address("ул. Абая 52, кв. 18")

    print("  Шаг 4: set_payment_method()")
    builder.set_payment_method("card")

    print("  Шаг 5: apply_promo_code()")
    builder.apply_promo_code("DROP10")

    order = builder.build()
    print(f"\n  Готовый заказ:\n{order}")
    print(f"\n  Промокоды в системе: {list(PROMO_CODES.keys())}")

    # Демо Директора
    print("\n  --- Директор (быстрый заказ) ---")
    builder2 = ConcreteOrderBuilder()
    director = OrderDirector(builder2)
    quick_order = director.make_quick_pickup_order("Stone Island Shadow Jacket", 130000)
    print(f"  {quick_order}")


def demo_factory() -> None:
    separator("3. ABSTRACT FACTORY — обработка по типу доставки")

    # ── Сценарий A: Заказ с доставкой ────────────────────────
    print("\n  [A] Заказ с курьерской доставкой:")

    builder_a = ConcreteOrderBuilder()
    order_a = (
        builder_a
        .set_product("Off-White Arrows Tee (White)", 42000)
        .set_delivery_type("delivery")
        .set_address("пр. Достык 22, оф. 5")
        .set_payment_method("online")
        .apply_promo_code("SUPREME")
        .build()
    )

    factory_a = get_order_factory("delivery")
    processor_a = factory_a.create_processor()
    notification_a = factory_a.create_notification()

    valid, _ = processor_a.validate(order_a)
    print(f"  Тип фабрики: {type(factory_a).__name__}")
    print(f"  Процессор:   {type(processor_a).__name__}")
    print(f"  Уведомление: {type(notification_a).__name__}")
    print(f"  Валидация:   {'✅ OK' if valid else '❌ FAIL'}")
    data_a = processor_a.process(order_a)
    print(f"  Стоимость доставки: {data_a['delivery_fee']} ₸")
    print(f"  Время: {data_a['estimated_time']}")

    # ── Сценарий B: Самовывоз ─────────────────────────────────
    print("\n  [B] Заказ с самовывозом:")

    builder_b = ConcreteOrderBuilder()
    order_b = (
        builder_b
        .set_product("KITH Classic Logo Cap", 22000)
        .set_delivery_type("pickup")
        .set_payment_method("cash")
        .build()
    )

    factory_b = get_order_factory("pickup")
    processor_b = factory_b.create_processor()
    notification_b = factory_b.create_notification()

    print(f"  Тип фабрики: {type(factory_b).__name__}")
    print(f"  Процессор:   {type(processor_b).__name__}")
    print(f"  Уведомление: {type(notification_b).__name__}")
    data_b = processor_b.process(order_b)
    print(f"  Стоимость доставки: {data_b['delivery_fee']} ₸  (бесплатно)")
    print(f"  Время: {data_b['estimated_time']}")


def demo_singleton_db() -> None:
    separator("4. SINGLETON DATABASE — единое хранилище")

    db = OrderDatabase()  # тот же экземпляр, что и раньше

    # Сохраняем тестовые заказы
    id1 = db.save_order(user_id=42, order_data={
        "product_name": "Тест 1", "total_price": 1000, "order_type": "delivery"
    })
    id2 = db.save_order(user_id=42, order_data={
        "product_name": "Тест 2", "total_price": 2000, "order_type": "pickup"
    })

    orders = db.get_user_orders(42)
    print(f"\n  Заказов у пользователя #42: {len(orders)}")
    for o in orders:
        print(f"  • #{o['id']} {o['product_name']} — {o['total_price']} ₸")

    # Проверяем, что новый вызов OrderDatabase() — тот же объект
    db_another = OrderDatabase()
    print(f"\n  Тот же объект БД: {db is db_another}")  # True
    print(f"  Заказы доступны через новую ссылку: {len(db_another.get_user_orders(42))}")


if __name__ == "__main__":
    print("\n🏗  ДЕМОНСТРАЦИЯ ПОРОЖДАЮЩИХ ПАТТЕРНОВ")
    print("   Telegram-бот «Оформление заказа»")

    demo_singleton()
    demo_builder()
    demo_factory()
    demo_singleton_db()

    print(f"\n{'═' * 55}")
    print("  ✅ Все паттерны успешно продемонстрированы!")
    print('═' * 55)
