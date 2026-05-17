"""
handlers/order_handler.py
─────────────────────────
Основной хендлер диалога оформления заказа.

Здесь видно, как три паттерна работают вместе:
  • Singleton  — BotConfig и OrderDatabase (единственные экземпляры)
  • Builder    — ConcreteOrderBuilder (пошаговое создание заказа)
  • Factory    — get_order_factory() (процессор + уведомление по типу доставки)

Каждый хендлер отвечает ровно за один шаг диалога → код легко читать и тестировать.
"""

import logging

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from handlers.keyboards import (
    PRODUCT_MAP,
    confirm_keyboard,
    delivery_keyboard,
    main_menu_keyboard,
    payment_keyboard,
    products_keyboard,
    promo_keyboard,
)
from handlers.states import OrderStates
from patterns.builder import PROMO_CODES, ConcreteOrderBuilder
from patterns.factory import get_order_factory
from patterns.singleton import BotConfig, OrderDatabase

logger = logging.getLogger(__name__)
router = Router()

# ── Ключ в FSM-хранилище для builder'а ───────────────────────
# Мы не храним сам объект builder в FSM (он не сериализуем),
# а храним промежуточные данные заказа как словарь.
BUILDER_KEY = "order_draft"


# ═════════════════════════════════════════════════════════════
#  ГЛАВНОЕ МЕНЮ
# ═════════════════════════════════════════════════════════════

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext) -> None:
    """Приветственное сообщение и главное меню."""
    await state.clear()
    config = BotConfig()  # Singleton: получаем единственный экземпляр конфигурации
    await message.answer(
        "👋 Добро пожаловать!\n\n"
        "Я бот эксклюзивного дропа лимитированной одежды.\n"
        "Здесь только оригинал — Supreme, Off-White, Stone Island и другие.\n\n"
        f"Валюта: *{config.currency}*\n\n"
        "🔥 Новый дроп уже здесь. Выбирай быстрее — размеры улетают!",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


@router.callback_query(F.data == "menu:order")
async def start_order(callback: CallbackQuery, state: FSMContext) -> None:
    """Начало оформления заказа — инициализация Builder'а."""
    await state.clear()
    # Инициализируем черновик заказа в FSM-хранилище
    await state.update_data({BUILDER_KEY: {}})

    await callback.message.edit_text(
        "🛍 *Шаг 1/5: Выберите товар*\n\n"
        "Наш каталог:",
        parse_mode="Markdown",
        reply_markup=products_keyboard(),
    )
    await state.set_state(OrderStates.choosing_product)
    await callback.answer()


@router.callback_query(F.data == "menu:my_orders")
async def my_orders(callback: CallbackQuery) -> None:
    """Просмотр истории заказов пользователя (через Singleton БД)."""
    db = OrderDatabase()  # Singleton: та же БД, что используется при сохранении
    orders = db.get_user_orders(callback.from_user.id)

    if not orders:
        await callback.message.edit_text(
            "📭 У вас пока нет заказов.\n\nОформите первый!",
            reply_markup=main_menu_keyboard(),
        )
        await callback.answer()
        return

    lines = ["📋 *Ваши заказы:*\n"]
    for o in orders[-5:]:  # показываем последние 5
        lines.append(
            f"• Заказ #{o['id']} — {o['product_name']}, "
            f"{o['total_price']:.0f} ₸ [{o['order_type']}]"
        )

    await callback.message.edit_text(
        "\n".join(lines),
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:about")
async def about_patterns(callback: CallbackQuery) -> None:
    """Информация о паттернах, применённых в боте."""
    text = (
        "🏗 *Паттерны проектирования в этом боте:*\n\n"
        "1️⃣ *Singleton* — `BotConfig` и `OrderDatabase` существуют "
        "в единственном экземпляре. Сколько раз ни вызови конструктор — "
        "всегда один объект.\n\n"
        "2️⃣ *Builder* — заказ собирается пошагово: товар → доставка → "
        "адрес → оплата → промокод. Каждый шаг — метод `ConcreteOrderBuilder`.\n\n"
        "3️⃣ *Abstract Factory* — для типа доставки («курьер» или «самовывоз») "
        "фабрика создаёт согласованную пару: `OrderProcessor` + `Notification`. "
        "Нельзя случайно перепутать логику."
    )
    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


# ═════════════════════════════════════════════════════════════
#  ШАГ 1: ВЫБОР ТОВАРА
# ═════════════════════════════════════════════════════════════

@router.callback_query(OrderStates.choosing_product, F.data.startswith("product:"))
async def step_product(callback: CallbackQuery, state: FSMContext) -> None:
    """Builder.set_product() — выбор товара."""
    product_id = callback.data.split(":")[1]
    product = PRODUCT_MAP.get(product_id)
    if not product:
        await callback.answer("Товар не найден.", show_alert=True)
        return

    # Сохраняем данные шага в FSM (имитируем Builder через словарь)
    await state.update_data({
        BUILDER_KEY: {
            "product_name": product["name"],
            "product_price": product["price"],
        }
    })

    await callback.message.edit_text(
        f"✅ Выбрано: *{product['name']}* — {product['price']} ₸\n\n"
        f"🚚 *Шаг 2/5: Выберите способ получения*",
        parse_mode="Markdown",
        reply_markup=delivery_keyboard(),
    )
    await state.set_state(OrderStates.choosing_delivery)
    await callback.answer()


# ═════════════════════════════════════════════════════════════
#  ШАГ 2: ТИП ДОСТАВКИ
# ═════════════════════════════════════════════════════════════

@router.callback_query(OrderStates.choosing_delivery, F.data.startswith("delivery:"))
async def step_delivery(callback: CallbackQuery, state: FSMContext) -> None:
    """Builder.set_delivery_type() — выбор типа доставки."""
    delivery_type = callback.data.split(":")[1]  # "delivery" | "pickup"

    data = await state.get_data()
    draft = data.get(BUILDER_KEY, {})
    draft["delivery_type"] = delivery_type
    await state.update_data({BUILDER_KEY: draft})

    if delivery_type == "delivery":
        await callback.message.edit_text(
            "📍 *Шаг 3/5: Введите адрес доставки*\n\n"
            "Напишите улицу, дом, квартиру:",
            parse_mode="Markdown",
        )
        await state.set_state(OrderStates.entering_address)
    else:
        # Самовывоз — адрес не нужен, пропускаем шаг
        draft["address"] = ""
        await state.update_data({BUILDER_KEY: draft})
        await callback.message.edit_text(
            "💳 *Шаг 4/5: Выберите способ оплаты*",
            parse_mode="Markdown",
            reply_markup=payment_keyboard(),
        )
        await state.set_state(OrderStates.choosing_payment)

    await callback.answer()


# ═════════════════════════════════════════════════════════════
#  ШАГ 3: ВВОД АДРЕСА (только для доставки)
# ═════════════════════════════════════════════════════════════

@router.message(OrderStates.entering_address)
async def step_address(message: Message, state: FSMContext) -> None:
    """Builder.set_address() — ввод адреса доставки."""
    address = message.text.strip()
    if len(address) < 5:
        await message.answer("⚠️ Адрес слишком короткий. Введите полный адрес:")
        return

    data = await state.get_data()
    draft = data.get(BUILDER_KEY, {})
    draft["address"] = address
    await state.update_data({BUILDER_KEY: draft})

    await message.answer(
        f"✅ Адрес: *{address}*\n\n"
        f"💳 *Шаг 4/5: Выберите способ оплаты*",
        parse_mode="Markdown",
        reply_markup=payment_keyboard(),
    )
    await state.set_state(OrderStates.choosing_payment)


# ═════════════════════════════════════════════════════════════
#  ШАГ 4: СПОСОБ ОПЛАТЫ
# ═════════════════════════════════════════════════════════════

@router.callback_query(OrderStates.choosing_payment, F.data.startswith("payment:"))
async def step_payment(callback: CallbackQuery, state: FSMContext) -> None:
    """Builder.set_payment_method() — выбор оплаты."""
    payment = callback.data.split(":")[1]

    data = await state.get_data()
    draft = data.get(BUILDER_KEY, {})
    draft["payment_method"] = payment
    await state.update_data({BUILDER_KEY: draft})

    labels = {"card": "💳 Карта", "cash": "💵 Наличные", "online": "📱 Онлайн"}

    await callback.message.edit_text(
        f"✅ Оплата: *{labels[payment]}*\n\n"
        f"🎟 *Шаг 5/5: Промокод*\n\n"
        f"Есть промокод? Попробуйте: `DROP10`, `SUPREME`, `HYPEBEAST`",
        parse_mode="Markdown",
        reply_markup=promo_keyboard(),
    )
    await state.set_state(OrderStates.entering_promo)
    await callback.answer()


# ═════════════════════════════════════════════════════════════
#  ШАГ 5: ПРОМОКОД
# ═════════════════════════════════════════════════════════════

@router.callback_query(OrderStates.entering_promo, F.data == "promo:skip")
async def step_promo_skip(callback: CallbackQuery, state: FSMContext) -> None:
    """Пользователь пропустил ввод промокода."""
    await _show_order_summary(callback.message, state)
    await state.set_state(OrderStates.confirming_order)
    await callback.answer()


@router.callback_query(OrderStates.entering_promo, F.data == "promo:enter")
async def step_promo_ask(callback: CallbackQuery) -> None:
    """Просим пользователя ввести промокод текстом."""
    await callback.message.edit_text(
        "✏️ Введите промокод:",
        parse_mode="Markdown",
    )
    await callback.answer()


@router.message(OrderStates.entering_promo)
async def step_promo_input(message: Message, state: FSMContext) -> None:
    """Builder.apply_promo_code() — обработка введённого промокода."""
    code = message.text.strip().upper()
    data = await state.get_data()
    draft = data.get(BUILDER_KEY, {})

    if code in PROMO_CODES:
        draft["promo_code"] = code
        draft["discount"] = PROMO_CODES[code]
        await state.update_data({BUILDER_KEY: draft})
        await message.answer(
            f"🎉 Промокод *{code}* применён!\n"
            f"Скидка: *{PROMO_CODES[code]:.0f} ₸*",
            parse_mode="Markdown",
        )
    else:
        await message.answer(f"⚠️ Промокод *{code}* не найден. Продолжаем без скидки.", parse_mode="Markdown")

    await _show_order_summary(message, state)
    await state.set_state(OrderStates.confirming_order)


# ═════════════════════════════════════════════════════════════
#  ШАГ 6: ПОДТВЕРЖДЕНИЕ
# ═════════════════════════════════════════════════════════════

@router.callback_query(OrderStates.confirming_order, F.data == "confirm:yes")
async def step_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    """
    Финальный шаг: применяем Builder + Factory для обработки заказа.

    1. ConcreteOrderBuilder.build() — собирает объект Order из черновика
    2. get_order_factory() — получаем подходящую фабрику (Factory Method)
    3. factory.create_processor().process() — обрабатываем заказ
    4. factory.create_notification().get_confirmation_message() — формируем текст
    5. OrderDatabase().save_order() — сохраняем через Singleton
    """
    data = await state.get_data()
    draft = data.get(BUILDER_KEY, {})

    # ── Builder: пошагово строим объект Order ─────────────────
    builder = ConcreteOrderBuilder()
    (
        builder
        .set_product(draft.get("product_name", ""), draft.get("product_price", 0))
        .set_delivery_type(draft.get("delivery_type", "pickup"))
        .set_address(draft.get("address", ""))
        .set_payment_method(draft.get("payment_method", "cash"))
    )
    if draft.get("promo_code"):
        builder.apply_promo_code(draft["promo_code"])

    order = builder.build()

    # ── Abstract Factory: выбираем семейство объектов ─────────
    factory = get_order_factory(order.delivery_type)
    processor = factory.create_processor()
    notification = factory.create_notification()

    # ── Валидация через процессор ─────────────────────────────
    valid, error_msg = processor.validate(order)
    if not valid:
        await callback.answer(f"⚠️ {error_msg}", show_alert=True)
        return

    # ── Обработка и сохранение ────────────────────────────────
    order_data = processor.process(order)

    db = OrderDatabase()  # Singleton: единая БД для всего приложения
    order_id = db.save_order(callback.from_user.id, order_data)

    # ── Уведомление через Factory ─────────────────────────────
    confirm_text = notification.get_confirmation_message(order, order_id)

    await callback.message.edit_text(
        confirm_text,
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )
    await state.clear()
    await callback.answer("Заказ оформлен! 🎉")

    logger.info(
        "Заказ #%d оформлен пользователем %d | тип: %s | сумма: %.0f",
        order_id, callback.from_user.id, order.delivery_type, order.total_price,
    )


@router.callback_query(OrderStates.confirming_order, F.data == "confirm:no")
async def step_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    """Пользователь отменил заказ."""
    await state.clear()
    await callback.message.edit_text(
        "❌ Заказ отменён.\n\nВернуться в меню:",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer("Заказ отменён")


# ═════════════════════════════════════════════════════════════
#  ВСПОМОГАТЕЛЬНАЯ ФУНКЦИЯ
# ═════════════════════════════════════════════════════════════

async def _show_order_summary(message: Message, state: FSMContext) -> None:
    """Показывает итоговую сводку заказа перед подтверждением."""
    data = await state.get_data()
    draft = data.get(BUILDER_KEY, {})
    config = BotConfig()

    # Строим Order только для отображения (без сохранения)
    builder = ConcreteOrderBuilder()
    (
        builder
        .set_product(draft.get("product_name", ""), draft.get("product_price", 0))
        .set_delivery_type(draft.get("delivery_type", "pickup"))
        .set_address(draft.get("address", ""))
        .set_payment_method(draft.get("payment_method", "cash"))
    )
    if draft.get("promo_code"):
        builder.apply_promo_code(draft["promo_code"])

    order = builder.build()

    await message.answer(
        f"📋 *Ваш заказ:*\n\n{order}\n\n"
        f"Подтвердите или отмените заказ:",
        parse_mode="Markdown",
        reply_markup=confirm_keyboard(),
    )
