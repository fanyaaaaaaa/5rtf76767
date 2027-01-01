from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.db import cart_clear, cart_set_qty, get_cart, get_user
from keyboards.catalog import cart_keyboard
from keyboards.main import main_menu
from utils.receipt import cart_lines

router = Router()


async def show_cart(call: CallbackQuery):
    items = await get_cart(call.from_user.id)
    lines, total = cart_lines(items)
    user = await get_user(call.from_user.id)
    district = (user or {}).get("district") or "не выбран"
    text = (
        f"🛒 <b>Корзина</b>\nРайон доставки: <b>{district}</b>\n\n"
        f"{lines}\n\n"
        f"Итого: <b>{total} ₽</b>"
    )
    await call.message.edit_text(text, reply_markup=cart_keyboard(items))
    await call.answer()


@router.callback_query(F.data == "cart")
async def cart(call: CallbackQuery):
    await show_cart(call)


@router.callback_query(F.data == "cart_clear")
async def clear(call: CallbackQuery):
    await cart_clear(call.from_user.id)
    await call.message.edit_text("🛒 Корзина очищена.", reply_markup=main_menu())
    await call.answer("Корзина очищена")


@router.callback_query(F.data.startswith("qty:"))
async def change_qty(call: CallbackQuery):
    rest = call.data[len("qty:"):]
    pid, _, delta_s = rest.rpartition(":")
    items = await get_cart(call.from_user.id)
    current = dict(items).get(pid, 0)
    if delta_s == "0":
        new_qty = 0
    else:
        new_qty = max(0, current + int(delta_s))
    await cart_set_qty(call.from_user.id, pid, new_qty)
    await show_cart(call)
