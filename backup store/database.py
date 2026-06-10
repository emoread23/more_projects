import aiosqlite
import os
from typing import Optional, List, Dict
from datetime import datetime, timedelta


class Database:
    def __init__(self, db_path: str = "bot.db"):
        self.db_path = db_path

    async def init_db(self):
        """Инициализация базы данных"""
        async with aiosqlite.connect(self.db_path) as db:
            # Пользователи
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    language TEXT DEFAULT 'ru',
                    balance REAL DEFAULT 0.0,
                    ref_balance REAL DEFAULT 0.0,
                    ref_count INTEGER DEFAULT 0,
                    accounts_bought INTEGER DEFAULT 0,
                    is_banned BOOLEAN DEFAULT 0,
                    is_shadow_banned BOOLEAN DEFAULT 0,
                    ban_reason TEXT,
                    ban_until TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    referrer_id INTEGER,
                    language_selected INTEGER DEFAULT 0,
                    FOREIGN KEY (referrer_id) REFERENCES users(user_id)
                )
            """)

            # Для старых баз, где столбца language_selected ещё нет
            try:
                await db.execute("ALTER TABLE users ADD COLUMN language_selected INTEGER DEFAULT 0")
            except aiosqlite.OperationalError:
                pass

            # Админы
            await db.execute("""
                CREATE TABLE IF NOT EXISTS admins (
                    user_id INTEGER PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Транзакции
            await db.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    type TEXT,  -- 'deposit', 'withdrawal', 'purchase', 'ref_exchange', 'ref_earn'
                    amount REAL,
                    description TEXT,
                    status TEXT DEFAULT 'pending',  -- 'pending', 'completed', 'cancelled'
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)

            # Покупки
            await db.execute("""
                CREATE TABLE IF NOT EXISTS purchases (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    product_type TEXT,  -- 'account', 'stealer', 'sessions'
                    product_id INTEGER,
                    amount REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)

            # Продукты (аккаунты)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT,  -- 'account', 'stealer', 'sessions'
                    name TEXT,
                    description TEXT,
                    price REAL,
                    quantity INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Бродкасты
            await db.execute("""
                CREATE TABLE IF NOT EXISTS broadcasts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT,
                    photo_path TEXT,
                    send_time TIMESTAMP,
                    order_num INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Настройки (цены, скидки)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            await db.commit()

            # Миграция: отметить существующих пользователей как выбравших язык
            cursor = await db.execute("SELECT value FROM settings WHERE key = 'language_selected_migrated'")
            migration_done = await cursor.fetchone()
            if not migration_done:
                await db.execute("""
                    UPDATE users 
                    SET language_selected = 1
                    WHERE COALESCE(language, '') != ''
                """)
                await db.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES ('language_selected_migrated', '1')"
                )
                await db.commit()

    async def get_user(self, user_id: int) -> Optional[Dict]:
        """Получить пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def get_user_by_username(self, username: str) -> Optional[Dict]:
        """Получить пользователя по username"""
        # Убираем @ если есть
        username = username.lstrip('@')
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM users WHERE username = ?", (username,)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def create_user(self, user_id: int, username: str = None, referrer_id: int = None):
        """Создать пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO users (user_id, username, referrer_id) VALUES (?, ?, ?)",
                (user_id, username, referrer_id)
            )
            if referrer_id:
                await db.execute(
                    "UPDATE users SET ref_count = ref_count + 1 WHERE user_id = ?",
                    (referrer_id,)
                )
            await db.commit()

    async def update_user_balance(self, user_id: int, amount: float, balance_type: str = "main"):
        """Обновить баланс пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            if balance_type == "main":
                await db.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
            elif balance_type == "ref":
                await db.execute("UPDATE users SET ref_balance = ref_balance + ? WHERE user_id = ?", (amount, user_id))
            await db.commit()

    async def update_user_ref_balance(self, user_id: int, amount: float):
        """Начислить на реферальный баланс"""
        await self.update_user_balance(user_id, amount, balance_type="ref")
    
    async def update_user_language(self, user_id: int, language: str):
        """Обновить язык пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE users SET language = ?, language_selected = 1 WHERE user_id = ?",
                (language, user_id)
            )
            await db.commit()

    async def exchange_ref_balance(self, user_id: int, amount: float):
        """Обменять реферальный баланс на основной"""
        async with aiosqlite.connect(self.db_path) as db:
            user = await self.get_user(user_id)
            if user and user['ref_balance'] >= amount:
                await db.execute("UPDATE users SET ref_balance = ref_balance - ?, balance = balance + ? WHERE user_id = ?",
                               (amount, amount, user_id))
                await db.commit()
                return True
            return False

    async def add_transaction(self, user_id: int, transaction_type: str, amount: float, description: str = "", status: str = "completed"):
        """Добавить транзакцию"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO transactions (user_id, type, amount, description, status) VALUES (?, ?, ?, ?, ?)",
                (user_id, transaction_type, amount, description, status)
            )
            await db.commit()

    async def add_purchase(self, user_id: int, product_type: str, product_id: int, amount: float, quantity: int = 1):
        """Добавить покупку"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO purchases (user_id, product_type, product_id, amount) VALUES (?, ?, ?, ?)",
                (user_id, product_type, product_id, amount)
            )
            # Для сессий увеличиваем счетчик на количество, для остальных - на 1
            increment = quantity if product_type == "sessions" else 1
            await db.execute("UPDATE users SET accounts_bought = accounts_bought + ? WHERE user_id = ?", (increment, user_id))
            await db.commit()

    async def get_user_transactions(self, user_id: int, limit: int = 50) -> List[Dict]:
        """Получить транзакции пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM transactions WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                (user_id, limit)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_user_purchases(self, user_id: int, limit: int = 50) -> List[Dict]:
        """Получить покупки пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM purchases WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                (user_id, limit)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_user_total_deposits(self, user_id: int) -> float:
        """Получить общую сумму пополнений пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE user_id = ? AND type = 'deposit' AND status = 'completed'",
                (user_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return row[0] if row else 0.0

    async def get_user_total_purchases(self, user_id: int) -> float:
        """Получить общую сумму покупок аккаунтов пользователя (не сессии)"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT COALESCE(SUM(amount), 0) as total FROM purchases WHERE user_id = ? AND product_type != 'sessions'",
                (user_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return row[0] if row else 0.0

    async def get_ref_stats(self, user_id: int) -> Dict:
        """Получить статистику рефералов"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            # Всего рефералов
            async with db.execute("SELECT COUNT(*) as count FROM users WHERE referrer_id = ?", (user_id,)) as cursor:
                total_refs = (await cursor.fetchone())['count']
            
            # Купили аккаунты
            async with db.execute("""
                SELECT COUNT(DISTINCT p.user_id) as count 
                FROM purchases p 
                JOIN users u ON p.user_id = u.user_id 
                WHERE u.referrer_id = ?
            """, (user_id,)) as cursor:
                bought_count = (await cursor.fetchone())['count']
            
            # Сумма покупок
            async with db.execute("""
                SELECT COALESCE(SUM(p.amount), 0) as total 
                FROM purchases p 
                JOIN users u ON p.user_id = u.user_id 
                WHERE u.referrer_id = ?
            """, (user_id,)) as cursor:
                total_bought = (await cursor.fetchone())['total']
            
            # Заработано всего
            async with db.execute("""
                SELECT COALESCE(SUM(amount), 0) as total 
                FROM transactions 
                WHERE user_id = ? AND type = 'ref_earn'
            """, (user_id,)) as cursor:
                total_earned = (await cursor.fetchone())['total']
            
            # Заработано за последний месяц
            month_ago = datetime.now() - timedelta(days=30)
            async with db.execute("""
                SELECT COALESCE(SUM(amount), 0) as total 
                FROM transactions 
                WHERE user_id = ? AND type = 'ref_earn' AND created_at >= ?
            """, (user_id, month_ago)) as cursor:
                month_earned = (await cursor.fetchone())['total']
            
            return {
                'total_refs': total_refs,
                'bought_count': bought_count,
                'total_bought': total_bought,
                'total_earned': total_earned,
                'month_earned': month_earned
            }

    async def is_admin(self, user_id: int) -> bool:
        """Проверить, является ли пользователь админом"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,)) as cursor:
                return await cursor.fetchone() is not None

    async def ban_user(self, user_id: int, reason: str = None, until: datetime = None, shadow: bool = False):
        """Забанить пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            if shadow:
                await db.execute("UPDATE users SET is_shadow_banned = 1 WHERE user_id = ?", (user_id,))
            else:
                await db.execute(
                    "UPDATE users SET is_banned = 1, ban_reason = ?, ban_until = ? WHERE user_id = ?",
                    (reason, until, user_id)
                )
            await db.commit()

    async def unban_user(self, user_id: int):
        """Разбанить пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE users SET is_banned = 0, is_shadow_banned = 0, ban_reason = NULL, ban_until = NULL WHERE user_id = ?",
                (user_id,)
            )
            await db.commit()

    async def get_products(self, product_type: str = None) -> List[Dict]:
        """Получить продукты"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if product_type:
                async with db.execute("SELECT * FROM products WHERE type = ? AND is_active = 1", (product_type,)) as cursor:
                    rows = await cursor.fetchall()
            else:
                async with db.execute("SELECT * FROM products WHERE is_active = 1", ()) as cursor:
                    rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_setting(self, key: str, default: str = None) -> str:
        """Получить настройку"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT value FROM settings WHERE key = ?", (key,)) as cursor:
                row = await cursor.fetchone()
                return row[0] if row else default

    async def set_setting(self, key: str, value: str):
        """Установить настройку"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
            await db.commit()

