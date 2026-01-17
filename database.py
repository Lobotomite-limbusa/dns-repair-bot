import aiosqlite
import os

DB_PATH = "services.db"

async def init_db():
    if os.path.exists(DB_PATH):
        return  # База уже существует

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            CREATE TABLE services (
                id INTEGER PRIMARY KEY,
                name TEXT,
                description TEXT,
                price INTEGER,
                duration_hours REAL,
                photo_path TEXT
            )
        ''')

        services = [
            ("Диагностика ПК", "Бесплатная диагностика неисправностей", 0, 0.5, "static/photos/repair1.jpg"),
            ("Замена термопасты", "Очистка от пыли + замена термопасты", 800, 1.0, "static/photos/repair2.jpg"),
            ("Ремонт блока питания", "Ремонт или замена БП", 2500, 3.0, "static/photos/repair3.jpg"),
            ("Замена оперативной памяти", "Установка новой ОЗУ", 500, 0.5, "static/photos/repair4.jpg"),
            ("Восстановление данных", "С HDD/SSD при аппаратных сбоях", 3000, 5.0, "static/photos/repair5.jpg"),
            ("Ремонт материнской платы", "Пайка, замена компонентов", 4500, 6.0, "static/photos/repair6.jpg"),
            ("Установка Windows", "Чистая установка ОС + драйвера", 1000, 1.5, "static/photos/repair7.jpg"),
            ("Замена SSD/HDD", "Перенос системы на новый диск", 1200, 1.0, "static/photos/repair8.jpg"),
            ("Ремонт ноутбука (перегрев)", "Чистка, замена термопасты, вентиляторов", 1500, 2.0, "static/photos/repair9.jpg"),
            ("Настройка Wi-Fi/сети", "Конфигурация роутера и ПК", 900, 1.0, "static/photos/repair10.jpg"),
        ]

        await db.executemany(
            "INSERT INTO services (name, description, price, duration_hours, photo_path) VALUES (?, ?, ?, ?, ?)",
            services
        )
        await db.commit()