from aiogram import F, Router
from aiogram.types import CallbackQuery

from catalog import get_brand, parse_product, product_title
from database.db import cart_add
from keyboards.catalog import brands_keyboard, product_keyboard, variants_keyboard

router = Router()


@router.callback_query(F.data == "catalog")
async def catalog(call: CallbackQuery):
    await call.message.edit_text(
        "🚬 <b>Каталог брендов</b>\n"
        "Нажмите на бренд, чтобы увидеть цвета и стоимость пачки.",
        reply_markup=brands_keyboard(),
    )
    await call.answer()


@router.callback_query(F.data.startswith("brand:"))
async def brand_view(call: CallbackQuery):
    slug = call.data.split(":", 1)[1]
    brand = get_brand(slug)
    if brand is None:
        await call.answer("Бренд не найден", show_alert=True)
        return
    await call.message.edit_text(
        f"🚬 <b>{brand.name}</b>\n\nВыберите цвет. Цена указана за пачку.",
        reply_markup=variants_keyboard(brand),
    )
    await call.answer()


@router.callback_query(F.data.startswith("prod:"))
async def product_view(call: CallbackQuery):
    pid = call.data.split(":", 1)[1]
    parsed = parse_product(pid)
    if not parsed:
        await call.answer("Товар не найден", show_alert=True)
        return
    brand, _, color, price = parsed
    await call.message.edit_text(
        f"🚬 <b>{brand.name} {color}</b>\n\n"
        f"Цена: <b>{price} ₽</b> / пачка\n\n"
        "Добавьте в корзину нужное количество.",
        reply_markup=product_keyboard(pid, brand.slug),
    )
    await call.answer()


def _pid_qty(data: str, prefix: str) -> tuple[str, int]:
    rest = data[len(prefix):]
    pid, _, qty_s = rest.rpartition(":")
    return pid, int(qty_s)


@router.callback_query(F.data.startswith("add:"))
async def add_to_cart(call: CallbackQuery):
    pid, qty = _pid_qty(call.data, "add:")
    if not parse_product(pid):
        await call.answer("Товар не найден", show_alert=True)
        return
    await cart_add(call.from_user.id, pid, qty)
    await call.answer(f"Добавлено: {product_title(pid)} × {qty}")


@router.callback_query(F.data.startswith("addgo:"))
async def add_and_go(call: CallbackQuery):
    from handlers.cart import show_cart

    pid, qty = _pid_qty(call.data, "addgo:")
    if not parse_product(pid):
        await call.answer("Товар не найден", show_alert=True)
        return
    await cart_add(call.from_user.id, pid, qty)
    await show_cart(call)
