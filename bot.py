import asyncio
import numpy as np
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from aiogram.filters import Command
from config import BOT_TOKEN, WEBSITE_URL, CONTACTS_URL, SERVICE_CENTERS
from database import init_db
import aiosqlite

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Хранилище выбора пользователя (для калькулятора)
user_selections = {}

def get_main_menu():
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="ℹ️ О сервисе"))
    builder.add(KeyboardButton(text="📍 Как добраться?"))
    builder.add(KeyboardButton(text="🕒 Время работы"))
    builder.add(KeyboardButton(text="🛠️ Услуги"))
    builder.add(KeyboardButton(text="🧮 Калькулятор ремонта"))
    builder.add(KeyboardButton(text="📞 Контакты"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    await message.answer(
        "Привет! 👋 Я — бот сервисного центра DNS.\nВыберите раздел:",
        reply_markup=get_main_menu()
    )

@dp.message(lambda msg: msg.text == "ℹ️ О сервисе")
async def about_service(message: types.Message):
    try:
        await message.answer_photo(
            photo=types.FSInputFile("static/photos/service.jpg"),
            caption=(
                "🔧 Официальный сервисный центр DNS!\n"
                "Профессиональный ремонт компьютеров, ноутбуков и периферии.\n"
                "Гарантия на все работы. Используем оригинальные комплектующие."
            )
        )
    except Exception as e:
        await message.answer("Фото сервиса временно недоступно.")
        print(f"Ошибка загрузки фото: {e}")

@dp.message(lambda msg: msg.text == "🕒 Время работы")
async def working_hours(message: types.Message):
    await message.answer("🕒 Общее время работы:\nПн–Вс: 10:00–22:00")

@dp.message(lambda msg: msg.text == "📞 Контакты")
async def contacts(message: types.Message):
    kb = [
        [types.InlineKeyboardButton(text="🌐 Перейти на сайт DNS", url=WEBSITE_URL)],
        [types.InlineKeyboardButton(text="📱 Написать / Позвонить", url=CONTACTS_URL)]
    ]
    await message.answer(
        "Связаться с нами можно через сайт:",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=kb)
    )

# === Как добраться ===
@dp.message(lambda msg: msg.text == "📍 Как добраться?")
async def location_handler(message: types.Message):
    kb = []
    for i, center in enumerate(SERVICE_CENTERS):
        kb.append([types.InlineKeyboardButton(text=center["name"], callback_data=f"loc_{i}")])
    await message.answer(
        "Выберите сервисный центр:",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=kb)
    )

@dp.callback_query(lambda c: c.data.startswith("loc_"))
async def send_location_details(callback: types.CallbackQuery):
    idx = int(callback.data.split("_")[1])
    center = SERVICE_CENTERS[idx]

    caption = (
        f"📍 <b>{center['name']}</b>\n\n"
        f"🏠 <b>Адрес:</b> {center['address']}\n"
        f"📞 <b>Телефон:</b> {center['phone']}\n"
        f"🕒 <b>Режим работы:</b> {center['hours']}"
    )

    lat, lon = center["location"]
    await callback.message.answer_location(latitude=lat, longitude=lon)

    kb = [[types.InlineKeyboardButton(text="🗺️ Открыть в Яндекс.Картах", url=center["map_url"])]]
    await callback.message.answer(caption, parse_mode="HTML", reply_markup=types.InlineKeyboardMarkup(inline_keyboard=kb))
    await callback.answer()

# === Услуги ===
@dp.message(lambda msg: msg.text == "🛠️ Услуги")
async def show_services(message: types.Message):
    async with aiosqlite.connect("services.db") as db:
        cursor = await db.execute("SELECT id, name, price FROM services")
        rows = await cursor.fetchall()

    kb = []
    for row in rows:
        kb.append([types.InlineKeyboardButton(text=f"{row[1]} — {row[2]} ₽", callback_data=f"service_{row[0]}")])
    kb.append([types.InlineKeyboardButton(text="⬅️ Назад", callback_data="back")])
    await message.answer(
        "Выберите услугу:",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=kb)
    )

@dp.callback_query(lambda c: c.data.startswith("service_"))
async def service_detail(callback: types.CallbackQuery):
    service_id = int(callback.data.split("_")[1])
    async with aiosqlite.connect("services.db") as db:
        cursor = await db.execute(
            "SELECT name, description, price, photo_path FROM services WHERE id = ?",
            (service_id,)
        )
        row = await cursor.fetchone()

    if row:
        name, desc, price, photo = row
        price_str = "Бесплатно" if price == 0 else f"{price} ₽"
        caption = f"🔧 <b>{name}</b>\n\n{desc}\n\nЦена: {price_str}"
        try:
            await callback.message.answer_photo(
                photo=types.FSInputFile(photo),
                caption=caption,
                parse_mode="HTML"
            )
        except Exception as e:
            await callback.message.answer(f"Ошибка загрузки фото для {name}.")
            print(e)
    await callback.answer()

@dp.callback_query(lambda c: c.data == "back")
async def back_to_menu(callback: types.CallbackQuery):
    await callback.message.answer("Возвращаемся в главное меню:", reply_markup=get_main_menu())
    await callback.answer()

# === Калькулятор ===
@dp.message(lambda msg: msg.text == "🧮 Калькулятор ремонта")
async def start_calculator(message: types.Message):
    user_id = message.from_user.id
    user_selections[user_id] = []

    async with aiosqlite.connect("services.db") as db:
        cursor = await db.execute("SELECT id, name, price FROM services")
        rows = await cursor.fetchall()

    kb = []
    for row in rows:
        kb.append([types.InlineKeyboardButton(text=f"{row[1]} — {row[2]} ₽", callback_data=f"calc_add_{row[0]}")])
    kb.append([types.InlineKeyboardButton(text="✅ Посчитать итог", callback_data="calc_finish")])
    await message.answer(
        "Выберите услуги для расчёта:",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=kb)
    )

@dp.callback_query(lambda c: c.data.startswith("calc_add_"))
async def add_to_calc(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    service_id = int(callback.data.split("_")[2])
    if user_id not in user_selections:
        user_selections[user_id] = []
    if service_id not in user_selections[user_id]:
        user_selections[user_id].append(service_id)
        await callback.answer("Добавлено!")
    else:
        await callback.answer("Уже выбрано.")

@dp.callback_query(lambda c: c.data == "calc_finish")
async def calc_finish(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    selections = user_selections.get(user_id, [])
    if not selections:
        await callback.message.answer("Вы не выбрали ни одной услуги.")
        return

    async with aiosqlite.connect("services.db") as db:
        placeholders = ','.join('?' * len(selections))
        cursor = await db.execute(
            f"SELECT name, price, duration_hours FROM services WHERE id IN ({placeholders})",
            selections
        )
        rows = await cursor.fetchall()

    names = [r[0] for r in rows]
    prices = np.array([r[1] for r in rows])
    durations = np.array([r[2] for r in rows])

    total_price = np.sum(prices)
    total_duration = np.sum(durations)
    discount = 0
    if total_price > 3000:
        discount = int(total_price * 0.1)
        total_price -= discount

    details = "\n".join([f"• {name}" for name in names])
    response = (
        f"🧾 <b>Ваш заказ:</b>\n{details}\n\n"
        f"💰 Сумма: {int(np.sum(prices))} ₽\n"
        f"🎁 Скидка 10%: {discount} ₽\n"
        f"💵 <b>Итого: {int(total_price)} ₽</b>\n"
        f"⏱️ Общее время работ: <b>{total_duration:.1f} ч</b>"
    )

    kb = [[types.InlineKeyboardButton(text="📲 Оформить заказ", url=CONTACTS_URL)]]
    await callback.message.answer(response, parse_mode="HTML", reply_markup=types.InlineKeyboardMarkup(inline_keyboard=kb))
    user_selections.pop(user_id, None)
    await callback.answer()

# === Запуск ===
async def main():
    await init_db()
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())