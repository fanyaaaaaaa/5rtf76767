from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.db import get_user, save_user, set_age_ok
from keyboards.main import age_gate, back_menu, main_menu

router = Router()


@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    u = message.from_user
    await save_user(u.id, u.username, u.first_name)
    user = await get_user(u.id)
    if not user or not user.get("age_ok"):
        await message.answer(
            "⚠️ <b>Продажа табачной продукции только лицам старше 18 лет.</b>\n\n"
            "Подтвердите возраст, чтобы продолжить.",
            reply_markup=age_gate(),
        )
        return
    district = user.get("district") or "не выбран"
    await message.answer(
        "👋 <b>Добро пожаловать в магазин!</b>\n\n"
        "Доставка по Краснодару. Выберите бренд — откроются цвета и цены.\n"
        f"Ваш район: <b>{district}</b>\n\n"
        "Оплата криптовалютой через бота @xRocket.",
        reply_markup=main_menu(),
    )


@router.callback_query(F.data == "age_yes")
async def age_yes(call: CallbackQuery):
    await save_user(call.from_user.id, call.from_user.username, call.from_user.first_name)
    await set_age_ok(call.from_user.id)
    await call.message.edit_text(
        "👋 <b>Добро пожаловать в магазин!</b>\n\n"
        "Доставка по Краснодару. Оплата через @xRocket.",
        reply_markup=main_menu(),
    )
    await call.answer()


@router.callback_query(F.data == "age_no")
async def age_no(call: CallbackQuery):
    await call.message.edit_text("⛔ Доступ запрещён: продажа только с 18 лет.")
    await call.answer()


@router.callback_query(F.data == "home")
async def home(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("🏠 <b>Главное меню</b>\nВыберите раздел:", reply_markup=main_menu())
    await call.answer()


@router.callback_query(F.data == "about")
async def about(call: CallbackQuery):
    await call.message.edit_text(
        "ℹ️ <b>О магазине</b>\n\n"
        "Доставка сигарет по районам Краснодара.\n"
        "Оплата криптовалютой в Telegram через бота @xRocket.\n\n"
        "Продажа только совершеннолетним.",
        reply_markup=back_menu(),
    )
    await call.answer()


@router.callback_query(F.data == "noop")
async def noop(call: CallbackQuery):
    await call.answer()
