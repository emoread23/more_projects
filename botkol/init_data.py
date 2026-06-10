"""
Скрипт для инициализации тестовых данных в базе данных
"""
import asyncio
import aiosqlite
from database import Database


async def init_sample_data():
    """Инициализация тестовых данных"""
    db = Database()
    await db.init_db()
    
    async with aiosqlite.connect(db.db_path) as conn:
        # Добавляем тестовые продукты
        products = [
            ("account", "Telegram Premium", "Премиум аккаунт Telegram с полным функционалом", 500.0, 10),
            ("account", "Discord Nitro", "Discord Nitro аккаунт на месяц", 300.0, 5),
            ("sessions", "Telegram Session", "Готовая сессия Telegram", 200.0, 20),
            ("sessions", "WhatsApp Session", "Готовая сессия WhatsApp", 250.0, 15),
        ]
        
        for product_type, name, description, price, quantity in products:
            await conn.execute(
                "INSERT OR IGNORE INTO products (type, name, description, price, quantity) VALUES (?, ?, ?, ?, ?)",
                (product_type, name, description, price, quantity)
            )
        
        await conn.commit()
        print("✅ Тестовые данные добавлены в базу данных")


if __name__ == "__main__":
    asyncio.run(init_sample_data())

