from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import ADMIN_ID
from database.db import get_order, get_stats, list_orders, set_notice, set_order_status
from keyboards.admin import admin_menu, order_admin_kb
from payments import xrocket
from utils.receipt import STATUS_RU, order_receipt

router = Router()


def is_admin_user(user_id: int) -> bool:
    return bool(ADMIN_ID) and user_id == ADMIN_ID


def _deny_msg(message: Message) -> bool:
    return not (message.from_user and is_admin_user(message.from_user.id))


@router.message(Command("admin"))
async def admin_help(message: Message):
    if _deny_msg(message):
        await message.answer("⛔ Нет доступа.")
        return
    await message.answer(
        "🛠 <b>Панель администратора</b>\n\n"
        "/stats — статистика\n"
        "/orders — последние заказы\n"
        "/setnotice текст — объявление\n\n"
        "Чеки оплаченных заказов приходят сюда автоматически.",
        reply_markup=admin_menu(),
    )


@router.message(Command("stats"))
async def stats_cmd(message: Message):
    if _deny_msg(message):
        await message.answer("⛔ Нет доступа.")
        return
    await message.answer(await _stats_text(), reply_markup=admin_menu())


@router.message(Command("orders"))
async def orders_cmd(message: Message):
    if _deny_msg(message):
        await message.answer("⛔ Нет доступа.")
        return
    await message.answer(await _orders_text(None), reply_markup=await _orders_kb(None))


@router.message(Command("setnotice"))
async def setnotice(message: Message):
    if _deny_msg(message):
        await message.answer("⛔ Нет доступа.")
        return
    notice = (message.text or "").partition(" ")[2].strip()
    if not notice:
        await message.answer("Использование: /setnotice текст объявления")
        return
    if len(notice) > 1500:
        await message.answer("Объявление слишком длинное (максимум 1500 символов).")
        return
    await set_notice(notice)
    await message.answer("✅ Объявление обновлено.")


@router.callback_query(F.data == "adm:home")
async def adm_home(call: CallbackQuery):
    if not is_admin_user(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return
    await call.message.edit_text("🛠 <b>Панель администратора</b>", reply_markup=admin_menu())
    await call.answer()


@router.callback_query(F.data == "adm:stats")
async def adm_stats(call: CallbackQuery):
    if not is_admin_user(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return
    await call.message.edit_text(await _stats_text(), reply_markup=admin_menu())
    await call.answer()


@router.callback_query(F.data.startswith("adm:list:"))
async def adm_list(call: CallbackQuery):
    if not is_admin_user(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return
    key = call.data.split(":")[2]
    status = None if key == "all" else key
    await call.message.edit_text(await _orders_text(status), reply_markup=await _orders_kb(status))
    await call.answer()


@router.callback_query(F.data.startswith("adm:ord:"))
async def adm_order(call: CallbackQuery):
    if not is_admin_user(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return
    order = await get_order(int(call.data.split(":")[2]))
    if not order:
        await call.answer("Нет такого заказа", show_alert=True)
        return
    await call.message.edit_text(
        order_receipt(order, for_admin=True),
        reply_markup=order_admin_kb(order["id"], order["status"]),
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm:chk:"))
async def adm_check(call: CallbackQuery):
    if not is_admin_user(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return
    from handlers.orders import mark_paid

    order = await get_order(int(call.data.split(":")[2]))
    if not order:
        await call.answer("Нет такого заказа", show_alert=True)
        return
    invoice = await xrocket.get_invoice(order.get("invoice_id"), order.get("client_invoice_id"))
    if invoice and xrocket.is_paid(invoice.status):
        order = await mark_paid(call.bot, order)
        await call.message.edit_text(
            order_receipt(order, for_admin=True),
            reply_markup=order_admin_kb(order["id"], order["status"]),
        )
        await call.answer("Оплачен")
        return
    await call.answer("Пока не оплачен", show_alert=True)


@router.callback_query(F.data.startswith("adm:st:"))
async def adm_status(call: CallbackQuery):
    if not is_admin_user(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return
    _, _, oid, status = call.data.split(":")
    order = await get_order(int(oid))
    if not order:
        await call.answer("Нет такого заказа", show_alert=True)
        return
    await set_order_status(int(oid), status)
    order = await get_order(int(oid))
    ru = STATUS_RU.get(status, status)
    try:
        if status == "delivered":
            await call.bot.send_message(order["user_id"], f"🚚 Заказ #{order['id']} доставлен. Спасибо!")
        elif status == "cancelled":
            await call.bot.send_message(order["user_id"], f"❌ Заказ #{order['id']} отменён администратором.")
    except Exception:
        pass
    await call.message.edit_text(
        f"Статус обновлён: <b>{ru}</b>\n\n" + order_receipt(order, for_admin=True),
        reply_markup=order_admin_kb(order["id"], order["status"]),
    )
    await call.answer("Обновлено")


async def _stats_text() -> str:
    s = await get_stats()
    districts = "\n".join(f"• {n}: {c}" for n, c in s["districts"]) or "нет"
    by_status = "\n".join(
        f"• {STATUS_RU.get(st, st)}: {c} шт / {amount} ₽" for st, c, amount in s["by_status"]
    ) or "нет заказов"
    return (
        "📊 <b>Статистика магазина</b>\n\n"
        f"👥 Пользователей: {s['users']}\n"
        f"📦 Заказов всего: {s['orders']}\n"
        f"💳 Ожидают оплату: {s['pending']}\n"
        f"✅ Оплачено: {s['paid']}\n"
        f"🚚 Доставлено: {s['delivered']}\n"
        f"💰 Выручка (оплаченные): <b>{s['revenue']} ₽</b>\n\n"
        f"<b>По статусам:</b>\n{by_status}\n\n"
        f"<b>Районы:</b>\n{districts}"
    )


async def _orders_text(status: str | None) -> str:
    title = "все" if not status else STATUS_RU.get(status, status)
    orders = await list_orders(status, 15)
    if not orders:
        return f"📋 Заказы ({title}): пусто"
    lines = [
        f"#{o['id']} {STATUS_RU.get(o['status'], o['status'])} — {o['amount_rub']} ₽ — {o.get('district') or '—'}"
        for o in orders
    ]
    return f"📋 <b>Заказы ({title})</b>\n\n" + "\n".join(lines)


async def _orders_kb(status: str | None) -> InlineKeyboardMarkup:
    orders = await list_orders(status, 10)
    rows = [[InlineKeyboardButton(text=f"#{o['id']}", callback_data=f"adm:ord:{o['id']}")] for o in orders]
    rows.append([InlineKeyboardButton(text="⬅️ Админ-панель", callback_data="adm:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
