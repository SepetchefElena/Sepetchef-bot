import asyncio
import json
import logging
import os

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    WebAppInfo,
)

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://sepetchefelena.github.io/Sepetchef-bot/")

router = Router()


class ShoppingFlow(StatesGroup):
    store = State()
    budget = State()
    days = State()
    persons = State()
    style = State()


def build_webapp_inline_kb(url: str = WEBAPP_URL) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🛒 Открыть SepetChef",
                    web_app=WebAppInfo(url=url),
                )
            ]
        ]
    )


def build_stores_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Migros"), KeyboardButton(text="BİM")],
            [KeyboardButton(text="A101"), KeyboardButton(text="Şok")],
        ],
        resize_keyboard=True,
    )


def build_days_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="3"), KeyboardButton(text="5"), KeyboardButton(text="7")],
        ],
        resize_keyboard=True,
    )


def build_persons_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="2"), KeyboardButton(text="4"), KeyboardButton(text="6"), KeyboardButton(text="8+")],
        ],
        resize_keyboard=True,
    )


def build_styles_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Смешанное (ТР + РФ)")],
            [KeyboardButton(text="Привычная домашняя (РФ)")],
            [KeyboardButton(text="Турецкая классика")],
            [KeyboardButton(text="Праздничный стол (НГ / ДР)")],
        ],
        resize_keyboard=True,
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(ShoppingFlow.store)
    await message.answer(
        "Привет! Это <b>SepetChef</b> — умная корзина и меню для Турции.\n\n"
        "Выберите супермаркет или откройте мини-приложение сразу по кнопке ниже:",
        parse_mode="HTML",
        reply_markup=build_stores_kb(),
    )
    await message.answer(
        "Быстрый запуск мини-сайта:",
        reply_markup=build_webapp_inline_kb(),
    )


@router.message(ShoppingFlow.store)
async def process_store(message: Message, state: FSMContext) -> None:
    store = (message.text or "").strip() or "Migros"
    await state.update_data(store=store)
    await state.set_state(ShoppingFlow.budget)
    await message.answer(
        f"Магазин: <b>{store}</b>.\nВведите бюджет закупки в лирах (например, <code>2500</code>):",
        parse_mode="HTML",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(ShoppingFlow.budget)
async def process_budget(message: Message, state: FSMContext) -> None:
    raw = "".join(ch for ch in (message.text or "") if ch.isdigit())
    budget = int(raw) if raw else 2500
    await state.update_data(budget=budget)
    await state.set_state(ShoppingFlow.days)
    await message.answer(
        f"Бюджет: <b>{budget} ₺</b>.\nНа сколько дней планируем меню?",
        parse_mode="HTML",
        reply_markup=build_days_kb(),
    )


@router.message(ShoppingFlow.days)
async def process_days(message: Message, state: FSMContext) -> None:
    raw = "".join(ch for ch in (message.text or "") if ch.isdigit())
    days = int(raw) if raw else 5
    await state.update_data(days=days)
    await state.set_state(ShoppingFlow.persons)
    await message.answer(
        f"Срок: <b>{days} дн.</b>\nНа сколько персон готовим?",
        parse_mode="HTML",
        reply_markup=build_persons_kb(),
    )


@router.message(ShoppingFlow.persons)
async def process_persons(message: Message, state: FSMContext) -> None:
    persons = (message.text or "").strip() or "2"
    await state.update_data(persons=persons)
    await state.set_state(ShoppingFlow.style)
    await message.answer(
        f"Персон: <b>{persons}</b>.\nВыберите стиль кухни:",
        parse_mode="HTML",
        reply_markup=build_styles_kb(),
    )


@router.message(ShoppingFlow.style)
async def process_style(message: Message, state: FSMContext) -> None:
    style = (message.text or "").strip() or "Смешанное (ТР + РФ)"
    await state.update_data(style=style)
    data = await state.get_data()
    await state.clear()

    summary = (
        f"<b>Готово! Настройки для {data.get('store', 'Migros')}</b>\n"
        f"• Бюджет: <b>{data.get('budget', 2500)} ₺</b>\n"
        f"• Срок: <b>{data.get('days', 5)} дн.</b> · Персон: <b>{data.get('persons', 2)}</b>\n"
        f"• Стиль: <b>{style}</b>\n\n"
        "Нажмите кнопку ниже, чтобы открыть интерактивную корзину, меню и КБЖУ:"
    )
    await message.answer(summary, parse_mode="HTML", reply_markup=ReplyKeyboardRemove())
    await message.answer("Открыть мини-приложение:", reply_markup=build_webapp_inline_kb())


@router.message(F.web_app_data)
async def process_webapp_data(message: Message) -> None:
    raw = message.web_app_data.data
    try:
        payload = json.loads(raw)
        store = payload.get("store", "Migros")
        total = payload.get("total", 0)
        items = payload.get("items", [])
        lines = [f"<b>Корзина из SepetChef ({store})</b>", f"Итого: <b>{total} ₺</b>", ""]
        for it in items[:20]:
            lines.append(f"• {it.get('name')} ×{it.get('qty')} — {it.get('price')} ₺")
        await message.answer("\n".join(lines), parse_mode="HTML")
    except Exception:
        await message.answer("Данные из мини-приложения получены!")


async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("Не задана переменная окружения BOT_TOKEN")
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
