import json

from catalog import product_title
from config import CITY, DELIVERY_FEE_RUB, SHOP_NAME

STATUS_RU = {
    "pending_payment": "ожидает оплату",
    "paid": "оплачен",
    "delivered": "доставлен",
    "cancelled": "отменён",
}


def cart_lines(items: list[tuple[str, int]]) -> tuple[str, int]:
    lines = []
    total = 0
    from catalog import parse_product

    for pid, qty in items:
        parsed = parse_product(pid)
        if not parsed:
            continue
        _, _, _, price = parsed
        sub = price * qty
        total += sub
        lines.append(f"• {product_title(pid)} × {qty} = {sub} ₽")
    if DELIVERY_FEE_RUB:
        lines.append(f"• Доставка: {DELIVERY_FEE_RUB} ₽")
        total += DELIVERY_FEE_RUB
    return "\n".join(lines) or "Корзина пуста", total


def order_receipt(order: dict, *, for_admin: bool = False) -> str:
    items = order["items_json"]
    if isinstance(items, str):
        items = json.loads(items)
    item_lines = "\n".join(
        f"• {it['title']} × {it['qty']} = {it['subtotal']} ₽" for it in items
    )
    status = STATUS_RU.get(order["status"], order["status"])
    user_bit = ""
    if for_admin:
        uname = f"@{order['username']}" if order.get("username") else "—"
        user_bit = (
            f"\n👤 Покупатель: {order.get('first_name') or '—'} ({uname})\n"
            f"🆔 Telegram ID: <code>{order['user_id']}</code>\n"
        )
    pay_link = order.get("pay_link") or "—"
    return (
        f"🧾 <b>Чек #{order['id']}</b> — {SHOP_NAME}\n"
        f"📍 {CITY}, {order.get('district') or 'район не указан'}\n"
        f"{user_bit}"
        f"📞 {order.get('phone') or '—'}\n"
        f"📫 {order.get('address') or '—'}\n\n"
        f"<b>Состав:</b>\n{item_lines}\n\n"
        f"💵 Итого: <b>{order['amount_rub']} ₽</b>\n"
        f"💎 К оплате: <b>{order['amount_crypto']} {order['currency']}</b>\n"
        f"📌 Статус: <b>{status}</b>\n"
        f"🔗 Счёт @xRocket: {pay_link}\n"
        f"🆔 Invoice: <code>{order.get('invoice_id') or '—'}</code>"
    )
