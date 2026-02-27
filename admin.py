import sqlite3
import os

def init_db():
    """Создает таблицы в базе данных"""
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
    print("✅ Таблицы успешно созданы!")

def clear_all_products():
    """Очищает все товары из базы"""
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products")
    conn.commit()
    conn.close()
    print("✅ Все старые товары удалены!")

def add_city_products():
    """Добавляет товары по городам"""
    init_db()
    
    # Сначала очищаем все старые товары
    clear_all_products()
    
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    
    # Товары по городам
    products = [
        # Москва
        ('Сувенир "Московский Кремль"', 'Москва', 1700, 'Набор магнитов с видами Кремля', 50, ''),
        ('Красная площадь в миниатюре', 'Москва', 2500, '3D пазл Красной площади', 30, ''),
        ('Московский чай', 'Москва', 900, 'Чай с московскими травами', 100, ''),
        
        # Челябинск
        ('Сувенир "Челябинский метеорит"', 'Челябинск', 1800, 'Копия метеорита в подарочной упаковке', 40, ''),
        ('Магнит "Челябинск"', 'Челябинск', 350, 'Керамический магнит с видами города', 200, ''),
        ('Уральские самоцветы', 'Челябинск', 2200, 'Набор камней с Урала', 25, ''),
        
        # Питер
        ('Разводные мосты', 'Питер', 2075, 'Светильник с изображением мостов', 35, ''),
        ('Сувенир "Медный всадник"', 'Питер', 1900, 'Статуэтка Медного всадника', 45, ''),
        ('Питерский дождик', 'Питер', 500, 'Зонт с символикой города', 80, ''),
        
        # Самара
        ('Сувенир "Самара космическая"', 'Самара', 3000, 'Модель ракеты "Союз"', 20, ''),
        ('Волжские просторы', 'Самара', 1200, 'Панно с видами Волги', 30, ''),
        ('Самарское пиво', 'Самара', 450, 'Сувенирная кружка с символикой', 150, ''),
        
        # Сочи
        ('Сувенир "Сочи Олимпийский"', 'Сочи', 3500, 'Олимпийский факел (копия)', 15, ''),
        ('Черноморский магнит', 'Сочи', 400, 'Магнит с дельфинами', 200, ''),
        ('Сочинский чай', 'Сочи', 850, 'Набор чая с краснодарского края', 60, ''),
        
        # Ижевск
        ('Сувенир "Ижевск оружейный"', 'Ижевск', 5500, 'Макет автомата Калашникова (сувенирный)', 10, ''),
        ('Ижевский магнит', 'Ижевск', 350, 'Магнит с достопримечательностями', 100, ''),
        ('Удмуртские узоры', 'Ижевск', 1500, 'Национальный орнамент на дереве', 25, ''),
    ]
    
    cursor.executemany('''
        INSERT INTO products (name, category, price, description, stock, image_url)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', products)
    
    conn.commit()
    
    # Подсчитываем товары по городам
    cursor.execute("SELECT category, COUNT(*) FROM products GROUP BY category")
    cities_count = cursor.fetchall()
    
    print(f"✅ Успешно добавлено {len(products)} товаров!")
    print("\n🏙️ ТОВАРЫ ПО ГОРОДАМ:")
    print("-" * 40)
    for city, count in cities_count:
        print(f"  • {city}: {count} товаров")
    
    conn.close()

def show_all_products():
    """Показать все товары"""
    init_db()
    
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, name, category, price, stock, description 
        FROM products 
        ORDER BY category, name
    ''')
    products = cursor.fetchall()
    
    if not products:
        print("📭 В базе нет товаров. Сначала добавьте товары (пункт 1).")
    else:
        print("\n" + "="*70)
        print("🏙️ ТЕКУЩИЕ ТОВАРЫ В МАГАЗИНЕ:")
        print("="*70)
        
        current_city = ""
        for product in products:
            if product[2] != current_city:
                current_city = product[2]
                print(f"\n🏙️ {current_city.upper()}:")
            print(f"  [{product[0]}] {product[1]}")
            print(f"      💰 {product[3]} ₽ | 📦 {product[4]} шт.")
            print(f"      📝 {product[5]}")
    
    conn.close()

def add_custom_product():
    """Добавить свой товар вручную"""
    init_db()
    
    print("\n➕ ДОБАВЛЕНИЕ НОВОГО ТОВАРА")
    print("-" * 40)
    
    name = input("📦 Название товара: ")
    
    print("\nВыберите город:")
    print("1. Москва")
    print("2. Челябинск")
    print("3. Питер")
    print("4. Самара")
    print("5. Сочи")
    print("6. Ижевск")
    print("7. Другой город")
    
    city_choice = input("Введите номер города (1-7): ")
    
    cities = {
        '1': 'Москва',
        '2': 'Челябинск',
        '3': 'Питер',
        '4': 'Самара',
        '5': 'Сочи',
        '6': 'Ижевск',
        '7': input("Введите название города: ")
    }
    category = cities.get(city_choice, 'Другой')
    
    try:
        price = float(input("💰 Цена (в рублях): "))
        stock = int(input("📦 Количество на складе: "))
    except ValueError:
        print("❌ Ошибка: цена и количество должны быть числами!")
        return
    
    description = input("📝 Описание товара: ")
    
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO products (name, category, price, description, stock, image_url)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (name, category, price, description, stock, ''))
    
    conn.commit()
    conn.close()
    
    print(f"✅ Товар '{name}' успешно добавлен в город '{category}'!")

def delete_product():
    """Удалить товар"""
    init_db()
    
    # Сначала показываем все товары
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, category, price FROM products ORDER BY category, name")
    products = cursor.fetchall()
    conn.close()
    
    if not products:
        print("📭 Нет товаров для удаления.")
        return
    
    print("\n🗑️ ДОСТУПНЫЕ ТОВАРЫ ДЛЯ УДАЛЕНИЯ:")
    print("-" * 40)
    
    current_city = ""
    for product in products:
        if product[2] != current_city:
            current_city = product[2]
            print(f"\n{current_city}:")
        print(f"  [{product[0]}] {product[1]} - {product[3]} ₽")
    
    try:
        product_id = int(input("\n🔍 Введите ID товара для удаления (0 для отмены): "))
        if product_id == 0:
            return
        
        conn = sqlite3.connect('shop.db')
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM products WHERE id = ?", (product_id,))
        product = cursor.fetchone()
        
        if product:
            confirm = input(f"Удалить товар '{product[0]}'? (да/нет): ")
            if confirm.lower() == 'да':
                cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
                conn.commit()
                print(f"✅ Товар '{product[0]}' удален!")
            else:
                print("❌ Удаление отменено")
        else:
            print("❌ Товар с таким ID не найден!")
        
        conn.close()
    except ValueError:
        print("❌ Введите корректный ID!")

def main_menu():
    """Главное меню"""
    while True:
        print("\n" + "="*40)
        print("🏙️ АДМИН-ПАНЕЛЬ МАГАЗИНА СУВЕНИРОВ")
        print("="*40)
        print("1. 📦 Добавить товары по городам")
        print("2. 👀 Посмотреть все товары")
        print("3. ➕ Добавить свой товар")
        print("4. ❌ Удалить товар")
        print("5. 🧹 Очистить все товары")
        print("6. 🚪 Выход")
        print("="*40)
        
        choice = input("Выберите действие (1-6): ")
        
        if choice == '1':
            add_city_products()
        elif choice == '2':
            show_all_products()
        elif choice == '3':
            add_custom_product()
        elif choice == '4':
            delete_product()
        elif choice == '5':
            confirm = input("⚠️ Точно удалить ВСЕ товары? (да/нет): ")
            if confirm.lower() == 'да':
                clear_all_products()
        elif choice == '6':
            print("👋 До свидания!")
            break
        else:
            print("❌ Неверный выбор. Попробуйте снова.")

if __name__ == '__main__':
    if not os.path.exists('shop.db'):
        print("🆕 Создаем новую базу данных...")
        init_db()
    main_menu()