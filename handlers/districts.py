from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.db import set_district
from keyboards.districts import DISTRICTS, districts_keyboard
from keyboards.main import back_menu

router = Router()


@router.callback_query(F.data == "districts")
async def districts(call: CallbackQuery):
    await call.message.edit_text(
        "📍 <b>Район доставки в Краснодаре</b>\n\n"
        "Выберите район — курьер приедет в выбранную зону.",
        reply_markup=districts_keyboard(),
    )
    await call.answer()


@router.callback_query(F.data.startswith("district:"))
async def choose_district(call: CallbackQuery):
    raw = call.data.split(":", 1)[1]
    if raw.isdigit() and 0 <= int(raw) < len(DISTRICTS):
        district = DISTRICTS[int(raw)]
    elif raw in DISTRICTS:
        district = raw
    else:
        await call.answer("Неизвестный район", show_alert=True)
        return
    await set_district(call.from_user.id, district)
    await call.message.edit_text(
        f"✅ Район доставки: <b>{district}</b>\n\n"
        "Теперь можно собрать заказ в каталоге.",
        reply_markup=back_menu(),
    )
    await call.answer("Район сохранён")
