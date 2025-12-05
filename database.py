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
            
            # Добавляем поле full_text если его нет (для существующих БД)
            try:
                await db.execute("ALTER TABLE orders ADD COLUMN full_text TEXT")
            except:
                pass  # Поле уже существует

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

            await db.commit()

    async def create_order(self, full_text: str) -> int:
        """Создание новой заявки из полного текста сообщения"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO orders (full_text)
                VALUES (?)
            """, (full_text,))
            await db.commit()
            return cursor.lastrowid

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

