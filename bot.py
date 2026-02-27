import asyncio
import logging
import sqlite3
from datetime import datetime

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder

# ========== НАСТРОЙКИ ==========
API_TOKEN = '8742546981:AAFlfhDl5bRnHggqjdx3Hgb71MaQVpNFiPg'
ADMIN_ID = 8206282101
# ===============================

# Состояния заказа
class OrderState(StatesGroup):
    choosing_category = State()
    choosing_product = State()
    entering_quantity = State()
    confirming_order = State()
    entering_contact = State()
    agreement = State()  # 👈 ДОБАВЛЕНО НОВОЕ СОСТОЯНИЕ
# Инициализация бота и диспетчера
bot = Bot(token=API_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Инициализация базы данных
def init_db():
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            description TEXT,
            stock INTEGER DEFAULT 0,
            image_url TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            user_name TEXT,
            contact TEXT,
            product_id INTEGER,
            product_name TEXT,
            quantity INTEGER,
            total_price REAL,
            status TEXT DEFAULT 'new',
            order_date TEXT,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# Клавиатуры
def get_main_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="🛍 Каталог"),
        KeyboardButton(text="📦 Мои заказы")
    )
    builder.row(
        KeyboardButton(text="ℹ️ О нас"),
        KeyboardButton(text="📞 Контакты")
    )
    return builder.as_markup(resize_keyboard=True)

def get_catalog_keyboard():
    builder = ReplyKeyboardBuilder()
    # Кнопка "Все города" первой
    builder.row(KeyboardButton(text="🇷🇺 Все города"))
    # Затем кнопки с городами в два ряда
    builder.row(
        KeyboardButton(text="🇷🇺 Москва"),
        KeyboardButton(text="🇷🇺 Челябинск")
    )
    builder.row(
        KeyboardButton(text="🇷🇺 Питер"),
        KeyboardButton(text="🇷🇺 Самара")
    )
    builder.row(
        KeyboardButton(text="🇷🇺 Сочи"),
        KeyboardButton(text="🇷🇺 Ижевск")
    )
    builder.row(KeyboardButton(text="◀️ Назад в меню"))
    return builder.as_markup(resize_keyboard=True)

# Обработчики команд
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_name = message.from_user.first_name
    await message.answer(
        f"👋 Добро пожаловать, {user_name}!\n\n"
        "🏙️ Магазин дури из городов России\n\n"
        "Здесь вы можете:\n"
        "• Купить дурь из разных городов\n"
        "• Сделать заказ\n"
        "• Отслеживать статус заказов\n\n"
        "Выберите действие:",
        reply_markup=get_main_keyboard()
    )

@dp.message(F.text == "🛍 Каталог")
async def show_catalog(message: types.Message):
    await message.answer(
        "Выберите город:",
        reply_markup=get_catalog_keyboard()
    )

# Обработчик для "Все города"
@dp.message(F.text == "🇷🇺 Все города")
async def show_all_cities_products(message: types.Message, state: FSMContext):
    await state.update_data(category="Все города")
    
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, category, price, description, stock FROM products WHERE stock > 0 ORDER BY category, name")
    products = cursor.fetchall()
    conn.close()
    
    if not products:
        await message.answer(f"😕 В магазине пока нет товаров.")
        return
    
    await message.answer("🏙️ *Все товары из всех городов:*", parse_mode="Markdown")
    
    current_city = ""
    for product in products:
        product_id, name, city, price, description, stock = product
        
        # Добавляем разделитель между городами
        if city != current_city:
            current_city = city
            await message.answer(f"\n🏙️ *{city}*", parse_mode="Markdown")
        
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[[
                InlineKeyboardButton(
                    text="🛒 Добавить в корзину", 
                    callback_data=f"add_{product_id}"
                )
            ]]
        )
        
        await message.answer(
            f"🎁 *{name}*\n\n"
            f"💰 Цена: {price} ₽\n"
            f"📝 Описание: {description}\n"
            f"📦 В наличии: {stock} шт.",
            parse_mode="Markdown",
            reply_markup=keyboard
        )

# Обработчики для каждого города
@dp.message(F.text.in_([
    "🇷🇺 Москва", "🇷🇺 Челябинск", "🇷🇺 Питер", 
    "🇷🇺 Самара", "🇷🇺 Сочи", "🇷🇺 Ижевск"
]))
async def show_products_by_city(message: types.Message, state: FSMContext):
    # Извлекаем название города без флага
    city = message.text.replace("🇷🇺 ", "")
    await state.update_data(category=city)
    
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, price, description, stock FROM products WHERE category = ? AND stock > 0", (city,))
    products = cursor.fetchall()
    conn.close()
    
    if not products:
        await message.answer(f"😕 В городе '{city}' пока нет товаров.")
        return
    
    await message.answer(f"🏙️ *Товары из города {city}:*", parse_mode="Markdown")
    
    for product in products:
        product_id, name, price, description, stock = product
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[[
                InlineKeyboardButton(
                    text="🛒 Добавить в корзину", 
                    callback_data=f"add_{product_id}"
                )
            ]]
        )
        
        await message.answer(
            f"🎁 *{name}*\n\n"
            f"💰 Цена: {price} ₽\n"
            f"📝 Описание: {description}\n"
            f"📦 В наличии: {stock} шт.",
            parse_mode="Markdown",
            reply_markup=keyboard
        )
@dp.message(OrderState.entering_contact)
async def process_contact(message: types.Message, state: FSMContext):
    contact = message.text
    data = await state.get_data()
    cart = data.get('cart', {})
    
    # Сохраняем контакт во временные данные
    await state.update_data(contact=contact)
    
    # Спрашиваем согласие
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Согласен", callback_data="agree_terms"),
                InlineKeyboardButton(text="❌ Не согласен", callback_data="cancel_order")
            ]
        ]
    )
    
    await message.answer(
        "📋 *Подтверждение согласия*\n\n"
        "Я подтверждаю, что:\n"
        "✅ Согласен на обработку персональных данных\n"
        "🤫 Обязуюсь не разглашать информацию о боте и его работе\n"
        "📱 Предоставленные контактные данные верны\n\n"
        "Для оформления заказа необходимо принять условия:",
        parse_mode="Markdown",
        reply_markup=keyboard
    )
    await state.set_state(OrderState.agreement)  # ИСПРАВЛЕНО

@dp.callback_query(F.data == "agree_terms", OrderState.agreement)  # ИСПРАВЛЕНО
async def agree_terms(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cart = data.get('cart', {})
    contact = data.get('contact', '')
    
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO orders (user_id, user_name, contact, product_id, product_name, quantity, total_price, order_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        callback.from_user.id,
        callback.from_user.full_name,
        contact,
        cart['product_id'],
        cart['product_name'],
        cart['quantity'],
        cart['total_price'],
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    # Отправляем уведомление администратору
    await bot.send_message(
        ADMIN_ID,
        f"🆕 *Новый заказ!*\n\n"
        f"Заказ №{order_id}\n"
        f"Клиент: {callback.from_user.full_name}\n"
        f"Товар: {cart['product_name']}\n"
        f"Количество: {cart['quantity']}\n"
        f"Сумма: {cart['total_price']} ₽\n"
        f"Контакт: {contact}\n\n"
        f"✅ Согласие на обработку данных получено",
        parse_mode="Markdown"
    )
    
    await callback.message.answer(
        f"✅ Заказ №{order_id} успешно оформлен!\n\n"
        f"Спасибо за доверие! Мы свяжемся с вами в ближайшее время.",
        reply_markup=get_main_keyboard()
    )
    
    await state.clear()
    await callback.answer()@dp.callback_query(F.data == "agree_terms", OrderState.agreement_confirmation)
async def agree_terms(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cart = data.get('cart', {})
    contact = data.get('contact', '')
    
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO orders (user_id, user_name, contact, product_id, product_name, quantity, total_price, order_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        callback.from_user.id,
        callback.from_user.full_name,
        contact,
        cart['product_id'],
        cart['product_name'],
        cart['quantity'],
        cart['total_price'],
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    # Отправляем уведомление администратору
    await bot.send_message(
        ADMIN_ID,
        f"🆕 *Новый заказ!*\n\n"
        f"Заказ №{order_id}\n"
        f"Клиент: {callback.from_user.full_name}\n"
        f"Товар: {cart['product_name']}\n"
        f"Количество: {cart['quantity']}\n"
        f"Сумма: {cart['total_price']} ₽\n"
        f"Контакт: {contact}\n\n"
        f"✅ Согласие на обработку данных получено",
        parse_mode="Markdown"
    )
    
    await callback.message.answer(
        f"✅ Заказ №{order_id} успешно оформлен!\n\n"
        f"Спасибо за доверие! Мы свяжемся с вами в ближайшее время.",
        reply_markup=get_main_keyboard()
    )
    
    await state.clear()
    await callback.answer()

@dp.callback_query(F.data.startswith("add_"))
async def add_to_cart(callback: types.CallbackQuery, state: FSMContext):
    product_id = int(callback.data.split('_')[1])
    
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    cursor.execute("SELECT name, price FROM products WHERE id = ?", (product_id,))
    product = cursor.fetchone()
    conn.close()
    
    if not product:
        await callback.answer("Товар не найден!")
        return
    
    await state.update_data(
        selected_product_id=product_id,
        selected_product_name=product[0],
        selected_product_price=product[1]
    )
    
    await callback.message.answer(
        f"Товар: {product[0]}\n"
        f"Цена: {product[1]} ₽\n\n"
        "Введите количество:"
    )
    await state.set_state(OrderState.entering_quantity)
    await callback.answer()

@dp.message(OrderState.entering_quantity)
async def process_quantity(message: types.Message, state: FSMContext):
    try:
        quantity = int(message.text)
        if quantity <= 0:
            await message.answer("Пожалуйста, введите положительное число.")
            return
        
        data = await state.get_data()
        total_price = data['selected_product_price'] * quantity
        
        cart_data = {
            'product_id': data['selected_product_id'],
            'product_name': data['selected_product_name'],
            'quantity': quantity,
            'total_price': total_price
        }
        await state.update_data(cart=cart_data)
        
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_order"),
                    InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_order")
                ]
            ]
        )
        
        await message.answer(
            f"🛒 Ваш заказ:\n\n"
            f"Товар: {data['selected_product_name']}\n"
            f"Количество: {quantity}\n"
            f"Сумма: {total_price} ₽\n\n"
            "Подтвердите заказ:",
            reply_markup=keyboard
        )
        await state.set_state(OrderState.confirming_order)
        
    except ValueError:
        await message.answer("Пожалуйста, введите число.")

@dp.callback_query(F.data == "confirm_order", OrderState.confirming_order)
async def confirm_order(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "📞 Для оформления заказа, пожалуйста, напишите свой Username и контактный номер телефона (через пробел)  "
    )
    await state.set_state(OrderState.entering_contact)
    await callback.answer()

@dp.message(OrderState.entering_contact)
async def process_contact(message: types.Message, state: FSMContext):
    contact = message.text
    data = await state.get_data()
    cart = data.get('cart', {})
    
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO orders (user_id, user_name, contact, product_id, product_name, quantity, total_price, order_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        message.from_user.id,
        message.from_user.full_name,
        contact,
        cart['product_id'],
        cart['product_name'],
        cart['quantity'],
        cart['total_price'],
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    # Отправляем уведомление администратору
    await bot.send_message(
        ADMIN_ID,
        f"🆕 *Новый заказ!*\n\n"
        f"Заказ №{order_id}\n"
        f"Клиент: {message.from_user.full_name}\n"
        f"Товар: {cart['product_name']}\n"
        f"Количество: {cart['quantity']}\n"
        f"Сумма: {cart['total_price']} ₽\n"
        f"Контакт: {contact}",
        parse_mode="Markdown"
    )
    
    await message.answer(
        f"✅ Заказ №{order_id} успешно оформлен! Насчёт заказа пишите @oxotniknaosinterov\n\n"
        f"Мы свяжемся с вами в ближайшее время.\n"
        f"Спасибо за покупку!",
        reply_markup=get_main_keyboard()
    )
    
    await state.clear()

@dp.callback_query(F.data == "cancel_order")
async def cancel_order(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer(
        "Заказ отменен. Возвращайтесь, когда будете готовы!",
        reply_markup=get_main_keyboard()
    )
    await callback.answer()

@dp.message(F.text == "📦 Мои заказы")
async def show_orders(message: types.Message):
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, product_name, quantity, total_price, status, order_date 
        FROM orders 
        WHERE user_id = ? 
        ORDER BY order_date DESC 
        LIMIT 10
    ''', (message.from_user.id,))
    orders = cursor.fetchall()
    conn.close()
    
    if not orders:
        await message.answer("У вас пока нет заказов.")
        return
    
    response = "📦 *Ваши последние заказы:*\n\n"
    for order in orders:
        status_emoji = "🟢" if order[4] == "completed" else "🟡" if order[4] == "processing" else "🔴"
        response += f"{status_emoji} Заказ №{order[0]}\n"
        response += f"Товар: {order[1]}\n"
        response += f"Количество: {order[2]}\n"
        response += f"Сумма: {order[3]} ₽\n"
        response += f"Статус: {order[4]}\n"
        response += f"Дата: {order[5]}\n\n"
    
    await message.answer(response, parse_mode="Markdown")

@dp.message(F.text == "ℹ️ О нас")
async def about_us(message: types.Message):
    await message.answer(
        "🏙️ *Магазин дури из городов России*\n\n"
        "Мы изготавливаем для вас лучшую дурь из разных уголков нашей страны!\n\n"
        "✅ Быстрая доставка\n"
        "✅ Гарантия качества\n\n"
        "👤 По всем вопросам: @oxotniknaosinterov",
        parse_mode="Markdown"
    )

@dp.message(F.text == "📞 Контакты")
async def contacts(message: types.Message):
    await message.answer(
        "📞 *Наши контакты*\n\n"
        "👤 Username: @oxotniknaosinterov\n"
        "🕒 Режим работы: круглосуточно\n\n"
        "✉️ По всем вопросам пишите в личные сообщения!",
        parse_mode="Markdown"
    )

@dp.message(F.text == "◀️ Назад в меню")
async def back_to_menu(message: types.Message):
    await message.answer(
        "Главное меню:",
        reply_markup=get_main_keyboard()
    )

async def main():
    init_db()
    # Удаляем вебхук перед запуском polling
    await bot.delete_webhook(drop_pending_updates=True)
    print("✅ Бот запущен!")
    print("🏙️ Магазин сувениров из городов России")
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())