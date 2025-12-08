"""Модуль для работы с базой данных"""
import aiosqlite
import os
from datetime import datetime
from typing import Optional, List, Dict


class Database:
    def __init__(self, db_path: str = "orders.db"):
        self.db_path = db_path

    async def init_db(self):
        """Инициализация базы данных и создание таблиц"""
        async with aiosqlite.connect(self.db_path) as db:
            # Таблица заявок
            await db.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_text TEXT NOT NULL,
                    address TEXT,
                    date TEXT,
                    time TEXT,
                    phone TEXT,
                    device_type TEXT,
                    problem TEXT,
                    status TEXT DEFAULT 'new',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    master_chat_id INTEGER,
                    master_username TEXT
                )
            """)
            
            # Миграция для существующих БД
            try:
                # Добавляем поле full_text если его нет
                await db.execute("ALTER TABLE orders ADD COLUMN full_text TEXT")
            except:
                pass  # Поле уже существует
            
            # Изменяем структуру существующей таблицы, если нужно
            # SQLite не поддерживает ALTER COLUMN, поэтому нужно пересоздать таблицу
            try:
                # Проверяем, есть ли ограничение NOT NULL на address
                cursor = await db.execute("PRAGMA table_info(orders)")
                columns = await cursor.fetchall()
                
                # Если таблица существует и address имеет NOT NULL, нужно пересоздать
                address_not_null = any(col[1] == 'address' and col[3] == 1 for col in columns)
                
                if address_not_null:
                    # Создаем временную таблицу с новой структурой
                    await db.execute("""
                        CREATE TABLE IF NOT EXISTS orders_new (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            full_text TEXT NOT NULL,
                            address TEXT,
                            date TEXT,
                            time TEXT,
                            phone TEXT,
                            device_type TEXT,
                            problem TEXT,
                            status TEXT DEFAULT 'new',
                            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                            master_chat_id INTEGER,
                            master_username TEXT
                        )
                    """)
                    
                    # Копируем данные из старой таблицы
                    await db.execute("""
                        INSERT INTO orders_new (id, full_text, address, date, time, phone, device_type, problem, status, created_at, master_chat_id, master_username)
                        SELECT id, 
                               COALESCE(full_text, ''),
                               address, date, time, phone, device_type, problem, 
                               COALESCE(status, 'new'),
                               COALESCE(created_at, CURRENT_TIMESTAMP),
                               master_chat_id, master_username
                        FROM orders
                    """)
                    
                    # Удаляем старую таблицу и переименовываем новую
                    await db.execute("DROP TABLE orders")
                    await db.execute("ALTER TABLE orders_new RENAME TO orders")
                    await db.commit()
            except Exception as e:
                print(f"Ошибка миграции БД: {e}")
                # Если миграция не удалась, просто продолжаем
                pass

            # Таблица чатов (мастеров)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS master_chats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER UNIQUE NOT NULL,
                    master_name TEXT,
                    is_active INTEGER DEFAULT 1
                )
            """)

            # Таблица отчетов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    report_type TEXT NOT NULL,
                    total_amount REAL,
                    cost_price REAL,
                    agreed_amount REAL,
                    work_description TEXT,
                    close_date TEXT,
                    close_time TEXT,
                    cancel_reason TEXT,
                    refusal_reason TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (order_id) REFERENCES orders(id)
                )
            """)

            # Таблица для отслеживания отправленных заявок в чаты мастеров
            await db.execute("""
                CREATE TABLE IF NOT EXISTS order_master_chats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    master_chat_id INTEGER NOT NULL,
                    sent_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (order_id) REFERENCES orders(id),
                    UNIQUE(order_id, master_chat_id)
                )
            """)

            await db.commit()

    async def create_order(self, full_text: str) -> int:
        """Создание новой заявки из полного текста сообщения"""
        async with aiosqlite.connect(self.db_path) as db:
            # Пытаемся вставить только full_text
            try:
                cursor = await db.execute("""
                    INSERT INTO orders (full_text)
                    VALUES (?)
                """, (full_text,))
                await db.commit()
                return cursor.lastrowid
            except Exception as e:
                # Если ошибка из-за NOT NULL, заполняем все поля
                if "NOT NULL" in str(e):
                    cursor = await db.execute("""
                        INSERT INTO orders (full_text, address, date, time, phone, device_type, problem)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (full_text, '', '', '', '', '', ''))
                    await db.commit()
                    return cursor.lastrowid
                else:
                    raise

    async def get_order(self, order_id: int) -> Optional[Dict]:
        """Получение заявки по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM orders WHERE id = ?", (order_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def get_all_orders(self, status: str = None) -> List[Dict]:
        """Получение всех заявок, опционально с фильтром по статусу"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if status:
                async with db.execute(
                    "SELECT * FROM orders WHERE status = ? ORDER BY id DESC", (status,)
                ) as cursor:
                    rows = await cursor.fetchall()
                    return [dict(row) for row in rows]
            else:
                async with db.execute(
                    "SELECT * FROM orders ORDER BY id DESC"
                ) as cursor:
                    rows = await cursor.fetchall()
                    return [dict(row) for row in rows]

    async def add_order_to_master_chat(self, order_id: int, master_chat_id: int):
        """Добавление записи о том, что заявка была отправлена в чат мастера"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute("""
                    INSERT OR IGNORE INTO order_master_chats (order_id, master_chat_id)
                    VALUES (?, ?)
                """, (order_id, master_chat_id))
                await db.commit()
            except Exception as e:
                print(f"Ошибка добавления заявки в чат мастера: {e}")

    async def get_master_orders(self, master_chat_id: int) -> List[Dict]:
        """Получение заявок, которые были отправлены в чат мастера"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT DISTINCT o.* FROM orders o
                INNER JOIN order_master_chats omc ON o.id = omc.order_id
                WHERE omc.master_chat_id = ?
                ORDER BY o.id DESC
            """, (master_chat_id,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def is_master_chat(self, chat_id: int) -> bool:
        """Проверка, является ли чат чатом мастера"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT 1 FROM master_chats WHERE chat_id = ? AND is_active = 1",
                (chat_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return row is not None

    async def update_order_status(
        self, order_id: int, status: str, master_chat_id: int = None, master_username: str = None
    ):
        """Обновление статуса заявки"""
        async with aiosqlite.connect(self.db_path) as db:
            if master_chat_id:
                await db.execute("""
                    UPDATE orders 
                    SET status = ?, master_chat_id = ?, master_username = ?
                    WHERE id = ?
                """, (status, master_chat_id, master_username, order_id))
            else:
                await db.execute("""
                    UPDATE orders SET status = ? WHERE id = ?
                """, (status, order_id))
            await db.commit()

    async def add_master_chat(self, chat_id: int, master_name: str = None):
        """Добавление чата мастера"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR REPLACE INTO master_chats (chat_id, master_name)
                VALUES (?, ?)
            """, (chat_id, master_name))
            await db.commit()

    async def get_master_chats(self) -> List[Dict]:
        """Получение списка активных чатов мастеров"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM master_chats WHERE is_active = 1"
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def remove_master_chat(self, chat_id: int):
        """Удаление чата мастера (деактивация)"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE master_chats 
                SET is_active = 0 
                WHERE chat_id = ?
            """, (chat_id,))
            await db.commit()

    async def create_report(
        self,
        order_id: int,
        report_type: str,
        total_amount: float = None,
        cost_price: float = None,
        agreed_amount: float = None,
        work_description: str = None,
        close_date: str = None,
        close_time: str = None,
        cancel_reason: str = None,
        refusal_reason: str = None
    ) -> int:
        """Создание отчета"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO reports (
                    order_id, report_type, total_amount, cost_price,
                    agreed_amount, work_description, close_date, close_time,
                    cancel_reason, refusal_reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                order_id, report_type, total_amount, cost_price,
                agreed_amount, work_description, close_date, close_time,
                cancel_reason, refusal_reason
            ))
            await db.commit()
            return cursor.lastrowid

