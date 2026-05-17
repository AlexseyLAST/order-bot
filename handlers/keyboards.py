"""
handlers/keyboards.py
─────────────────────
Вспомогательные функции для создания inline-клавиатур.
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


# ── Каталог лимитированной одежды ────────────────────────────
PRODUCTS: list[dict] = [
    {"id": "p1", "name": "Supreme Box Logo Hoodie FW24",   "price": 85000,  "emoji": "🔴"},
    {"id": "p2", "name": "Off-White Arrows Tee (White)",   "price": 42000,  "emoji": "⬜"},
    {"id": "p3", "name": "Stone Island Shadow Jacket",     "price": 130000, "emoji": "🧥"},
    {"id": "p4", "name": "Palace Tri-Ferg Longsleeve",     "price": 38000,  "emoji": "🔺"},
    {"id": "p5", "name": "Stussy 8-Ball Fleece Crewneck",  "price": 55000,  "emoji": "🎱"},
    {"id": "p6", "name": "Carhartt WIP Detroit Jacket",    "price": 67000,  "emoji": "🟤"},
    {"id": "p7", "name": "KITH Classic Logo Cap",          "price": 22000,  "emoji": "🧢"},
]

PRODUCT_MAP: dict[str, dict] = {p["id"]: p for p in PRODUCTS}


def products_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора товара."""
    buttons = [
        [InlineKeyboardButton(
            text=f"{p['emoji']} {p['name']} — {p['price']:,} ₸",
            callback_data=f"product:{p['id']}"
        )]
        for p in PRODUCTS
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def delivery_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚚 Курьерская доставка", callback_data="delivery:delivery")],
        [InlineKeyboardButton(text="🏪 Самовывоз",           callback_data="delivery:pickup")],
    ])


def payment_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 Банковская карта", callback_data="payment:card")],
        [InlineKeyboardButton(text="💵 Наличные",         callback_data="payment:cash")],
        [InlineKeyboardButton(text="📱 Онлайн-оплата",   callback_data="payment:online")],
    ])


def promo_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎟 Ввести промокод", callback_data="promo:enter")],
        [InlineKeyboardButton(text="⏭ Пропустить",       callback_data="promo:skip")],
    ])


def confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Подтвердить заказ", callback_data="confirm:yes")],
        [InlineKeyboardButton(text="❌ Отменить",          callback_data="confirm:no")],
    ])


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👕 Каталог дропа",  callback_data="menu:order")],
        [InlineKeyboardButton(text="📋 Мои заказы",     callback_data="menu:my_orders")],
        [InlineKeyboardButton(text="ℹ️ О паттернах",     callback_data="menu:about")],
    ])
