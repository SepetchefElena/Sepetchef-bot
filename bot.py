import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")

router = Router()


class ShoppingFlow(StatesGroup):
    choosing_store = State()
    entering_budget = State()
    entering_pantry = State()
    choosing_style = State()


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🛒 Собрать корзину и меню")],
            [
                KeyboardButton(text="🔄 Аналоги РФ → ТР"),
                KeyboardButton(text="🎄 Праздники и гости"),
            ],
            [KeyboardButton(text="🏠 Что уже есть дома")],
        ],
        resize_keyboard=True,
    )


def stores_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Migros"), KeyboardButton(text="BİM")],
            [KeyboardButton(text="ŞOK"), KeyboardButton(text="A101")],
            [KeyboardButton(text="⬅️ Назад в меню")],
        ],
        resize_keyboard=True,
    )


def style_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Смешанное (ТР + РФ)")],
            [KeyboardButton(text="Привычная домашняя (РФ)")],
            [KeyboardButton(text="Турецкая классика")],
        ],
        resize_keyboard=True,
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Привет! Я <b>SepetChef</b> — помогу собрать продуктовую корзину в лирах "
        "под турецкие магазины, учесть остатки дома и составить меню с КБЖУ.\n\n"
        "Выберите действие на клавиатуре:",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )


@router.message(F.text == "⬅️ Назад в меню")
async def back_to_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Главное меню:", reply_markup=main_menu_keyboard())


@router.message(F.text == "🛒 Собрать корзину и меню")
async def start_shopping(message: Message, state: FSMContext) -> None:
    await state.set_state(ShoppingFlow.choosing_store)
    await message.answer(
        "Выберите сеть супермаркетов:",
        reply_markup=stores_keyboard(),
    )


@router.message(ShoppingFlow.choosing_store, F.text.in_({"Migros", "BİM", "ŞOK", "A101"}))
async def process_store(message: Message, state: FSMContext) -> None:
    await state.update_data(store=message.text)
    await state.set_state(ShoppingFlow.entering_budget)
    await message.answer(
        f"Магазин: <b>{message.text}</b>.\n"
        "Напишите бюджет в лирах (например: <code>2500</code>) и при желании "
        "число дней и порций (например: <code>2500 на 4 дня, 2 порции</code>).",
        parse_mode="HTML",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(ShoppingFlow.entering_budget)
async def process_budget(message: Message, state: FSMContext) -> None:
    await state.update_data(budget_raw=message.text.strip())
    await state.set_state(ShoppingFlow.entering_pantry)
    await message.answer(
        "Что <b>уже есть дома</b> (не включаем в список покупок, но учитываем в рецептах)?\n"
        "Напишите через запятую или отправьте <code>нет</code>.",
        parse_mode="HTML",
    )


@router.message(ShoppingFlow.entering_pantry)
async def process_pantry(message: Message, state: FSMContext) -> None:
    pantry_text = "" if message.text.strip().lower() == "нет" else message.text.strip()
    await state.update_data(pantry=pantry_text)
    await state.set_state(ShoppingFlow.choosing_style)
    await message.answer(
        "Выберите стиль меню:",
        reply_markup=style_keyboard(),
    )


@router.message(ShoppingFlow.choosing_style)
async def process_style(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    style = message.text.strip()
    await state.clear()

    summary = (
        f"✅ Параметры приняты:\n"
        f"• Сеть: <b>{data.get('store')}</b>\n"
        f"• Бюджет и период: <b>{data.get('budget_raw')}</b>\n"
        f"• Уже есть дома: <b>{data.get('pantry') or 'не указано'}</b>\n"
        f"• Стиль меню: <b>{style}</b>\n\n"
        "База запущена! Дальше подключим сюда каталог цен и расчёт рецептов с КБЖУ."
    )
    await message.answer(summary, parse_mode="HTML", reply_markup=main_menu_keyboard())


@router.message(F.text == "🔄 Аналоги РФ → ТР")
async def analogs_info(message: Message) -> None:
    await message.answer(
        "<b>Частые замены в турецких магазинах:</b>\n"
        "• Сметана → <i>Süzme yoğurt</i> или сливки <i>Krema</i>\n"
        "• Гречка → <i>Karabuğday</i> (лучше слегка прокалить на сухой сковороде)\n"
        "• Творог для сырников → <i>Tuzsuz lor peyniri</i> (несолёный)\n"
        "• Слоёное тесто для «Наполеона» → <i>Milföy hamuru</i>\n"
        "• Солёные огурчики для салатов → <i>Kornişon turşu</i>",
        parse_mode="HTML",
    )


@router.message(F.text == "🎄 Праздники и гости")
async def holidays_info(message: Message) -> None:
    await message.answer(
        "Праздничный режим собирает сет закупок с разделением на "
        "<b>«купить заранее»</b> и <b>«купить свежим»</b> с учётом числа гостей.",
        parse_mode="HTML",
    )


@router.message(F.text == "🏠 Что уже есть дома")
async def pantry_info(message: Message) -> None:
    await message.answer(
        "При сборке корзины бот вычитает продукты, которые уже лежат дома, "
        "чтобы не тратить бюджет повторно, но задействует их в меню.",
        parse_mode="HTML",
    )


async def main() -> None:
    if not BOT_TOKEN:
        raise ValueError("Не задан BOT_TOKEN в переменных окружения!")
    logging.basicConfig(level=logging.INFO)
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
