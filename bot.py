import asyncio
import html
import json
import logging
import os
from urllib.parse import urlencode

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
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


def build_webapp_url(
    store: str = "Migros",
    budget: int = 2500,
    days: int = 5,
    persons: str = "2",
    style: str = "РФ + ТР (микс)",
) -> str:
    base = WEBAPP_URL.split("?")[0]
    query = urlencode(
        {
            "store": store,
            "budget": budget,
            "days": days,
            "persons": persons,
            "style": style,
        }
    )
    return f"{base}?{query}"


def build_main_reply_kb(
    store: str = "Migros",
    budget: int = 2500,
    days: int = 5,
    persons: str = "2",
    style: str = "РФ + ТР (микс)",
) -> ReplyKeyboardMarkup:
    webapp_link = build_webapp_url(
        store=store,
        budget=budget,
        days=days,
        persons=persons,
        style=style,
    )
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="🛒 Собрать корзину и меню",
                    web_app=WebAppInfo(url=webapp_link),
                )
            ],
            [
                KeyboardButton(text="🔄 Настроить параметры заново"),
            ],
        ],
        resize_keyboard=True,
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
            [
                KeyboardButton(text="2"),
                KeyboardButton(text="4"),
                KeyboardButton(text="6"),
                KeyboardButton(text="8+"),
            ],
        ],
        resize_keyboard=True,
    )


def build_styles_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="РФ + ТР (микс)")],
            [KeyboardButton(text="Русская домашняя (РФ)")],
            [KeyboardButton(text="Турецкая кухня (ТР)")],
            [KeyboardButton(text="Праздничный стол")],
        ],
        resize_keyboard=True,
    )


@router.message(CommandStart())
@router.message(F.text == "🔄 Настроить параметры заново")
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(ShoppingFlow.store)
    await message.answer(
        "Привет! Это <b>SepetChef</b> — умная корзина и меню для Турции.\n\n"
        "Выберите супермаркет или сразу нажмите <b>«🛒 Собрать корзину и меню»</b> внизу:",
        parse_mode="HTML",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [
                    KeyboardButton(
                        text="🛒 Собрать корзину и меню",
                        web_app=WebAppInfo(url=build_webapp_url()),
                    )
                ],
                [KeyboardButton(text="Migros"), KeyboardButton(text="BİM")],
                [KeyboardButton(text="A101"), KeyboardButton(text="Şok")],
            ],
            resize_keyboard=True,
        ),
    )


@router.message(ShoppingFlow.store)
async def process_store(message: Message, state: FSMContext) -> None:
    store = (message.text or "").strip() or "Migros"
    if store not in {"Migros", "BİM", "A101", "Şok"}:
        store = "Migros"
    await state.update_data(store=store)
    await state.set_state(ShoppingFlow.budget)
    await message.answer(
        f"Магазин: <b>{html.escape(store)}</b>.\n"
        "Введите бюджет закупки в лирах (например, <code>2500</code>):",
        parse_mode="HTML",
        reply_markup=build_main_reply_kb(store=store),
    )


@router.message(ShoppingFlow.budget)
async def process_budget(message: Message, state: FSMContext) -> None:
    raw = "".join(ch for ch in (message.text or "") if ch.isdigit())
    budget = int(raw) if raw else 2500
    data = await state.get_data()
    store = data.get("store", "Migros")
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
        f"Персон: <b>{html.escape(persons)}</b>.\nВыберите стиль кухни:",
        parse_mode="HTML",
        reply_markup=build_styles_kb(),
    )


@router.message(ShoppingFlow.style)
async def process_style(message: Message, state: FSMContext) -> None:
    style = (message.text or "").strip() or "РФ + ТР (микс)"
    await state.update_data(style=style)
    data = await state.get_data()
    await state.clear()

    store = data.get("store", "Migros")
    budget = data.get("budget", 2500)
    days = data.get("days", 5)
    persons = data.get("persons", "2")

    summary = (
        f"<b>Готово! Настройки для {html.escape(store)}</b>\n"
        f"• Бюджет: <b>{budget} ₺</b>\n"
        f"• Срок: <b>{days} дн.</b> · Персон: <b>{html.escape(str(persons))}</b>\n"
        f"• Стиль: <b>{html.escape(style)}</b>\n\n"
        "Нажмите <b>«🛒 Собрать корзину и меню»</b> внизу, чтобы открыть приложение:"
    )
    await message.answer(
        summary,
        parse_mode="HTML",
        reply_markup=build_main_reply_kb(
            store=store,
            budget=budget,
            days=days,
            persons=str(persons),
            style=style,
        ),
    )


@router.message(F.web_app_data)
async def process_webapp_data(message: Message) -> None:
    raw = message.web_app_data.data
    try:
        payload = json.loads(raw)

        store_raw = str(payload.get("store", "Migros"))
        budget_num = int(payload.get("budget", 2500) or 2500)
        total_num = int(payload.get("total", 0) or 0)
        balance_num = int(
            payload.get("balance")
            if payload.get("balance") is not None
            else (budget_num - total_num)
        )
        days_num = int(payload.get("days", 5) or 5)
        persons_raw = str(payload.get("persons", 2))
        cuisine_raw = str(payload.get("cuisine") or payload.get("style") or "РФ + ТР (микс)")
        diet_raw = str(payload.get("diet", "balance"))
        kcal_num = int(payload.get("kcal", 1980) or 1980)
        bju_list = payload.get("bju") or [0, 0, 0]
        p_g = int(bju_list[0] if len(bju_list) > 0 else 0)
        f_g = int(bju_list[1] if len(bju_list) > 1 else 0)
        c_g = int(bju_list[2] if len(bju_list) > 2 else 0)
        note_raw = str(payload.get("note") or "").strip()

        diet_labels = {
            "balance": "Баланс",
            "protein": "Высокий белок",
            "light": "Лёгкий",
            "meatless": "Без мяса",
        }
        diet_text = diet_labels.get(diet_raw, diet_raw)

        if balance_num >= 0:
            balance_line = f"⚖️ Баланс: остаток <b>{balance_num} ₺</b>"
        else:
            balance_line = f"⚠️ Баланс: перерасход <b>{abs(balance_num)} ₺</b>"

        items = payload.get("items", [])

        lines = [
            f"<b>🛒 {html.escape(store_raw)} · {days_num} дн. · {html.escape(persons_raw)} чел.</b>",
            f"🍽 {html.escape(cuisine_raw)} · {html.escape(diet_text)}",
            f"💰 Бюджет: <b>{budget_num} ₺</b> · Итого: <b>{total_num} ₺</b>",
            balance_line,
            f"🎯 КБЖУ: <b>{kcal_num} ккал</b> (Б {p_g}г · Ж {f_g}г · У {c_g}г)",
        ]

        if note_raw:
            lines.append(f"📝 Заметка: <i>{html.escape(note_raw)}</i>")

        lines.append("")
        lines.append("<b>Список покупок:</b>")

        for it in items[:40]:
            name = html.escape(str(it.get("name", "")))
            qty = int(it.get("qty", 1) or 1)
            unit_price = int(it.get("price", 0) or 0)
            line_sum = int(it.get("sum", unit_price * qty) or 0)
            lines.append(f"☐ {name} ×{qty} — {line_sum} ₺")

        text = "\n".join(lines)[:4096]

        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=build_main_reply_kb(
                store=store_raw,
                budget=budget_num,
                days=days_num,
                persons=persons_raw,
                style=cuisine_raw,
            ),
        )
    except Exception as exc:
        logging.exception("Ошибка обработки web_app_data: %s", exc)
        await message.answer(
            "Данные из мини-приложения получены!",
            reply_markup=build_main_reply_kb(),
        )


async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("Не задана переменная окружения BOT_TOKEN")
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())