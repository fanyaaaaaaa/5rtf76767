import asyncio
import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware, Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, Message, TelegramObject

from config import ADMIN_ID, BOT_TOKEN
from database.db import get_user, init_db, pending_payment_orders
from handlers.admin import router as admin_router
from handlers.cart import router as cart_router
from handlers.catalog import router as catalog_router
from handlers.districts import router as districts_router
from handlers.notices import router as notice_router
from handlers.orders import mark_paid, router as orders_router
from handlers.start import router as start_router
from payments import xrocket


class AgeMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = None
        if isinstance(event, CallbackQuery) and event.from_user:
            if event.data in {"age_yes", "age_no"}:
                return await handler(event, data)
            user = event.from_user
        elif isinstance(event, Message) and event.from_user:
            text = event.text or ""
            if text.startswith("/start"):
                return await handler(event, data)
            user = event.from_user
        if user:
            if ADMIN_ID and user.id == ADMIN_ID and isinstance(event, Message):
                text = event.text or ""
                if text.startswith("/admin") or text.startswith("/stats") or text.startswith("/orders") or text.startswith("/setnotice"):
                    return await handler(event, data)
            row = await get_user(user.id)
            if not row or not row.get("age_ok"):
                if isinstance(event, CallbackQuery):
                    await event.answer("Сначала /start и подтверждение возраста 18+", show_alert=True)
                elif isinstance(event, Message):
                    await event.answer("Сначала откройте /start и подтвердите, что вам есть 18 лет.")
                return None
        return await handler(event, data)

log = logging.getLogger(__name__)


async def payment_watcher(bot: Bot):
    while True:
        try:
            if xrocket.configured():
                for order in await pending_payment_orders():
                    invoice = await xrocket.get_invoice(order.get("invoice_id"), order.get("client_invoice_id"))
                    if invoice and xrocket.is_paid(invoice.status):
                        await mark_paid(bot, order)
        except Exception:
            log.exception("Ошибка проверки оплат")
        await asyncio.sleep(25)


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("Укажите BOT_TOKEN в файле .env")
    await init_db()
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.message.middleware(AgeMiddleware())
    dp.callback_query.middleware(AgeMiddleware())
    dp.include_routers(
        start_router,
        catalog_router,
        cart_router,
        districts_router,
        orders_router,
        notice_router,
        admin_router,
    )
    logging.basicConfig(level=logging.INFO)
    logging.info("Магазин запущен")
    watcher = asyncio.create_task(payment_watcher(bot))
    try:
        await dp.start_polling(bot)
    finally:
        watcher.cancel()


if __name__ == "__main__":
    asyncio.run(main())
