from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from catalog import BRANDS, Brand, product_id


def brands_keyboard():
    rows, row = [], []
    for brand in BRANDS:
        row.append(InlineKeyboardButton(text=brand.name, callback_data=f"brand:{brand.slug}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="⬅️ Главное меню", callback_data="home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def variants_keyboard(brand: Brand):
    rows = []
    for i, (color, price) in enumerate(brand.variants):
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{color} — {price} ₽",
                    callback_data=f"prod:{product_id(brand.slug, i)}",
                )
            ]
        )
    rows.append([InlineKeyboardButton(text="⬅️ К брендам", callback_data="catalog")])
    rows.append([InlineKeyboardButton(text="🛒 Корзина", callback_data="cart")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product_keyboard(pid: str, brand_slug: str):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="+1", callback_data=f"add:{pid}:1"),
                InlineKeyboardButton(text="+5", callback_data=f"add:{pid}:5"),
            ],
            [InlineKeyboardButton(text="🛒 В корзину и открыть", callback_data=f"addgo:{pid}:1")],
            [InlineKeyboardButton(text="⬅️ Цвета бренда", callback_data=f"brand:{brand_slug}")],
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="home")],
        ]
    )


def cart_keyboard(items: list[tuple[str, int]]):
    rows = []
    for pid, qty in items:
        rows.append(
            [
                InlineKeyboardButton(text="➖", callback_data=f"qty:{pid}:-1"),
                InlineKeyboardButton(text=f"{qty} шт", callback_data="noop"),
                InlineKeyboardButton(text="➕", callback_data=f"qty:{pid}:1"),
                InlineKeyboardButton(text="🗑", callback_data=f"qty:{pid}:0"),
            ]
        )
    if items:
        rows.append([InlineKeyboardButton(text="✅ Оформить заказ", callback_data="checkout")])
        rows.append([InlineKeyboardButton(text="🧹 Очистить корзину", callback_data="cart_clear")])
    rows.append([InlineKeyboardButton(text="🚬 Каталог", callback_data="catalog")])
    rows.append([InlineKeyboardButton(text="⬅️ Главное меню", callback_data="home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
