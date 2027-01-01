from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def admin_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Статистика", callback_data="adm:stats")],
            [
                InlineKeyboardButton(text="💳 Ожидают оплату", callback_data="adm:list:pending_payment"),
                InlineKeyboardButton(text="✅ Оплачены", callback_data="adm:list:paid"),
            ],
            [
                InlineKeyboardButton(text="🚚 Доставлены", callback_data="adm:list:delivered"),
                InlineKeyboardButton(text="📋 Все заказы", callback_data="adm:list:all"),
            ],
            [InlineKeyboardButton(text="🏠 В магазин", callback_data="home")],
        ]
    )


def order_admin_kb(order_id: int, status: str):
    rows = []
    if status == "pending_payment":
        rows.append([InlineKeyboardButton(text="🔄 Проверить оплату", callback_data=f"adm:chk:{order_id}")])
        rows.append([InlineKeyboardButton(text="❌ Отменить", callback_data=f"adm:st:{order_id}:cancelled")])
    if status == "paid":
        rows.append([InlineKeyboardButton(text="🚚 Отметить доставленным", callback_data=f"adm:st:{order_id}:delivered")])
    rows.append([InlineKeyboardButton(text="⬅️ Админ-панель", callback_data="adm:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
