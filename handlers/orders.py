from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from catalog import parse_product, product_title
from config import ADMIN_ID, PAY_CURRENCY
from database.db import (
    cart_clear,
    create_order,
    get_cart,
    get_order,
    get_user,
    get_user_orders,
    set_contact,
    set_order_status,
    update_order_invoice,
)
from keyboards.districts import districts_keyboard
from keyboards.main import back_menu, main_menu
from payments import xrocket
from utils.receipt import STATUS_RU, cart_lines, order_receipt

router = Router()


class Checkout(StatesGroup):
    address = State()
    phone = State()


def pay_keyboard(order: dict) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if order.get("pay_link"):
        builder.row(InlineKeyboardButton(text="💳 Оплатить в @xRocket", url=order["pay_link"]))
    builder.row(InlineKeyboardButton(text="🔄 Я оплатил, проверить", callback_data=f"paychk:{order['id']}"))
    if order["status"] == "pending_payment":
        builder.row(InlineKeyboardButton(text="❌ Отменить заказ", callback_data=f"paycancel:{order['id']}"))
    builder.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="home"))
    return builder.as_markup()


async def mark_paid(bot, order: dict):
    if order["status"] in {"paid", "delivered"}:
        return order
    await set_order_status(order["id"], "paid")
    order = await get_order(order["id"])
    receipt = order_receipt(order, for_admin=True)
    try:
        await bot.send_message(order["user_id"], "✅ Оплата получена!\n\n" + order_receipt(order))
    except Exception:
        pass
    if ADMIN_ID:
        try:
            await bot.send_message(
                ADMIN_ID,
                "✅ <b>Оплата по чеку получена</b>\n\n" + receipt,
            )
        except Exception:
            pass
    return order


@router.callback_query(F.data == "checkout")
async def checkout_start(call: CallbackQuery, state: FSMContext):
    items = await get_cart(call.from_user.id)
    if not items:
        await call.answer("Корзина пуста", show_alert=True)
        return
    user = await get_user(call.from_user.id)
    if not user or not user.get("district"):
        await call.message.edit_text(
            "📍 Сначала выберите район доставки.",
            reply_markup=districts_keyboard(),
        )
        await call.answer()
        return
    await state.set_state(Checkout.address)
    hint = f"\nРанее: {user['address']}" if user.get("address") else ""
    await call.message.edit_text(
        f"📫 Введите адрес доставки в районе <b>{user['district']}</b> "
        f"(улица, дом, квартира).{hint}\n\n"
        "Или отправьте /start, чтобы отменить."
    )
    await call.answer()


@router.message(Checkout.address)
async def checkout_address(message: Message, state: FSMContext):
    address = (message.text or "").strip()
    if len(address) < 5:
        await message.answer("Слишком короткий адрес. Укажите улицу и дом.")
        return
    await state.update_data(address=address)
    await set_contact(message.from_user.id, address=address)
    user = await get_user(message.from_user.id)
    await state.set_state(Checkout.phone)
    hint = f"\nРанее: {user['phone']}" if user and user.get("phone") else ""
    await message.answer(f"📞 Введите номер телефона для курьера.{hint}")


@router.message(Checkout.phone)
async def checkout_phone(message: Message, state: FSMContext):
    raw = (message.text or "").strip()
    digits = "".join(ch for ch in raw if ch.isdigit())
    if len(digits) < 10:
        await message.answer("Укажите номер телефона, минимум 10 цифр.")
        return
    data = await state.get_data()
    await state.clear()
    await set_contact(message.from_user.id, phone=raw)
    items = await get_cart(message.from_user.id)
    if not items:
        await message.answer("Корзина пуста.", reply_markup=main_menu())
        return
    user = await get_user(message.from_user.id)
    lines, total = cart_lines(items)
    payload = []
    for pid, qty in items:
        parsed = parse_product(pid)
        if not parsed:
            continue
        _, _, _, price = parsed
        payload.append({"id": pid, "title": product_title(pid), "qty": qty, "price": price, "subtotal": price * qty})
    try:
        rate = await xrocket.get_usdt_rub_rate()
        amount_crypto = xrocket.rub_to_crypto(total, rate)
    except Exception:
        amount_crypto = xrocket.rub_to_crypto(total, 0)

    order_id = await create_order(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        user["district"],
        data["address"],
        raw,
        payload,
        total,
        amount_crypto,
        PAY_CURRENCY,
    )
    client_id = f"order-{order_id}"
    description = f"Заказ #{order_id} {user['district']} / {total} ₽"
    if not xrocket.configured():
        await message.answer(
            "⚠️ Оплата временно недоступна: администратор не указал XROCKET_API_TOKEN.\n"
            f"Заказ #{order_id} создан, но счёт не выставлен.",
            reply_markup=main_menu(),
        )
        if ADMIN_ID:
            await message.bot.send_message(
                ADMIN_ID,
                f"⚠️ Заказ #{order_id} без счёта: нет XROCKET_API_TOKEN.\n"
                + order_receipt(await get_order(order_id), for_admin=True),
            )
        return

    try:
        invoice = await xrocket.create_invoice(
            amount=amount_crypto,
            description=description,
            client_invoice_id=client_id,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
        )
    except Exception as exc:
        await message.answer(
            f"Не удалось создать счёт в @xRocket.\n<code>{exc}</code>",
            reply_markup=main_menu(),
        )
        if ADMIN_ID:
            await message.bot.send_message(ADMIN_ID, f"❌ Ошибка инвойса заказа #{order_id}: {exc}")
        return

    await update_order_invoice(order_id, invoice.id, client_id, invoice.pay_link)
    await cart_clear(message.from_user.id)
    order = await get_order(order_id)
    text = (
        f"✅ Заказ <b>#{order_id}</b> создан.\n\n"
        f"{lines}\n\n"
        f"💵 {total} ₽  ≈  <b>{amount_crypto} {PAY_CURRENCY}</b>\n"
        f"Доставка: {user['district']}, {data['address']}\n\n"
        "Нажмите кнопку и оплатите счёт в боте @xRocket. "
        "После оплаты нажмите «Я оплатил»."
    )
    await message.answer(text, reply_markup=pay_keyboard(order))
    if ADMIN_ID:
        await message.bot.send_message(
            ADMIN_ID,
            "🆕 <b>Новый заказ, счёт выставлен</b>\n\n" + order_receipt(order, for_admin=True),
        )


@router.callback_query(F.data.startswith("paychk:"))
async def pay_check(call: CallbackQuery):
    order_id = int(call.data.split(":")[1])
    order = await get_order(order_id)
    if not order or order["user_id"] != call.from_user.id:
        await call.answer("Заказ не найден", show_alert=True)
        return
    if order["status"] in {"paid", "delivered"}:
        await call.message.edit_text("✅ Этот заказ уже оплачен.\n\n" + order_receipt(order), reply_markup=back_menu())
        await call.answer()
        return
    invoice = await xrocket.get_invoice(order.get("invoice_id"), order.get("client_invoice_id"))
    if invoice and xrocket.is_paid(invoice.status):
        order = await mark_paid(call.bot, order)
        await call.message.edit_text("✅ Оплата подтверждена.\n\n" + order_receipt(order), reply_markup=back_menu())
        await call.answer("Оплачено")
        return
    await call.answer("Оплата ещё не поступила. Оплатите счёт в @xRocket и попробуйте снова.", show_alert=True)


@router.callback_query(F.data.startswith("paycancel:"))
async def pay_cancel(call: CallbackQuery):
    order_id = int(call.data.split(":")[1])
    order = await get_order(order_id)
    if not order or order["user_id"] != call.from_user.id:
        await call.answer("Заказ не найден", show_alert=True)
        return
    if order["status"] != "pending_payment":
        await call.answer("Этот заказ уже нельзя отменить", show_alert=True)
        return
    await set_order_status(order_id, "cancelled")
    await call.message.edit_text(f"❌ Заказ #{order_id} отменён.", reply_markup=main_menu())
    await call.answer("Отменён")
    if ADMIN_ID:
        await call.bot.send_message(ADMIN_ID, f"❌ Покупатель отменил заказ #{order_id}")


@router.callback_query(F.data == "my_orders")
async def my_orders(call: CallbackQuery):
    orders = await get_user_orders(call.from_user.id)
    if not orders:
        await call.message.edit_text("📦 У вас пока нет заказов.", reply_markup=back_menu())
        await call.answer()
        return
    lines = []
    for o in orders:
        st = STATUS_RU.get(o["status"], o["status"])
        lines.append(f"#{o['id']} — {o['amount_rub']} ₽ — {st}")
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            *[
                [InlineKeyboardButton(text=f"Заказ #{o['id']}", callback_data=f"myord:{o['id']}")]
                for o in orders[:8]
            ],
            [InlineKeyboardButton(text="⬅️ Главное меню", callback_data="home")],
        ]
    )
    await call.message.edit_text("📦 <b>Мои заказы</b>\n\n" + "\n".join(lines), reply_markup=kb)
    await call.answer()


@router.callback_query(F.data.startswith("myord:"))
async def my_order(call: CallbackQuery):
    order = await get_order(int(call.data.split(":")[1]))
    if not order or order["user_id"] != call.from_user.id:
        await call.answer("Заказ не найден", show_alert=True)
        return
    kb = pay_keyboard(order) if order["status"] == "pending_payment" else back_menu()
    await call.message.edit_text(order_receipt(order), reply_markup=kb)
    await call.answer()
