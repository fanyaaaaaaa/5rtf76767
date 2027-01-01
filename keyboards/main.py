from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🚬 Каталог", callback_data="catalog")],
            [InlineKeyboardButton(text="🛒 Корзина", callback_data="cart")],
            [InlineKeyboardButton(text="📍 Район доставки", callback_data="districts")],
            [
                InlineKeyboardButton(text="📦 Мои заказы", callback_data="my_orders"),
                InlineKeyboardButton(text="📢 Объявления", callback_data="notice"),
            ],
            [InlineKeyboardButton(text="ℹ️ О магазине", callback_data="about")],
        ]
    )


def back_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⬅️ Главное меню", callback_data="home")]]
    )


def age_gate():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Мне есть 18 лет", callback_data="age_yes")],
            [InlineKeyboardButton(text="❌ Мне нет 18 лет", callback_data="age_no")],
        ]
    )
