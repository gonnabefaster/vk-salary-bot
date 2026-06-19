# database.py
import sqlite3
import aiosqlite
from typing import List, Optional, Dict, Any
from pathlib import Path
from contextlib import asynccontextmanager

from config import DB_PATH, config
from models import SalaryCalculation


class Database:
    """Асинхронная обёртка над SQLite с использованием aiosqlite"""
    
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._init_sync()
    
    def _init_sync(self):
        """Синхронная инициализация базы данных (выполняется при старте)"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Таблица направлений работы
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS directions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    hours_per_shift REAL NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица истории расчётов
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS calculations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    direction TEXT NOT NULL,
                    shifts INTEGER NOT NULL,
                    hours_per_shift REAL NOT NULL,
                    hourly_rate INTEGER NOT NULL,
                    base_salary REAL NOT NULL,
                    bonus REAL NOT NULL,
                    gross_salary REAL NOT NULL,
                    tax REAL NOT NULL,
                    net_salary REAL NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Добавляем направления
            directions = [
                ("Разработчик", 8.0),
                ("Дизайнер", 7.5),
                ("Менеджер", 8.0),
                ("Аналитик", 7.0),
                ("Тестировщик", 8.0),
                ("Системный администратор", 8.5),
                ("DevOps-инженер", 8.0),
                ("Продукт-менеджер", 8.0),
                ("HR-менеджер", 7.0),
                ("Маркетолог", 7.5),
            ]
            
            cursor.executemany(
                "INSERT OR IGNORE INTO directions (name, hours_per_shift) VALUES (?, ?)",
                directions
            )
            conn.commit()
    
    @asynccontextmanager
    async def get_connection(self):
        """Асинхронный контекстный менеджер для подключения"""
        async with aiosqlite.connect(self.db_path) as conn:
            yield conn
    
    async def get_directions(self) -> List[str]:
        """Получить список всех направлений"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT name FROM directions ORDER BY name"
            )
            rows = await cursor.fetchall()
            return [row[0] for row in rows]
    
    async def get_hours_per_shift(self, direction: str) -> Optional[float]:
        """Получить количество часов за смену по названию направления"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT hours_per_shift FROM directions WHERE name = ?",
                (direction,)
            )
            row = await cursor.fetchone()
            return row[0] if row else None
    
    async def save_calculation(self, user_id: int, calc: SalaryCalculation) -> int:
        """Сохранить расчёт в историю и вернуть ID записи"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                """
                INSERT INTO calculations (
                    user_id, direction, shifts, hours_per_shift, hourly_rate,
                    base_salary, bonus, gross_salary, tax, net_salary
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    calc.direction,
                    calc.shifts,
                    calc.hours_per_shift,
                    calc.hourly_rate,
                    calc.base_salary,
                    calc.bonus,
                    calc.gross_salary,
                    calc.tax,
                    calc.net_salary
                )
            )
            await conn.commit()
            return cursor.lastrowid
    
    async def get_history(self, user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """Получить последние расчёты пользователя"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                """
                SELECT direction, shifts, net_salary, created_at 
                FROM calculations 
                WHERE user_id = ? 
                ORDER BY created_at DESC 
                LIMIT ?
                """,
                (user_id, limit)
            )
            rows = await cursor.fetchall()
            return [
                {
                    "direction": row[0],
                    "shifts": row[1],
                    "net_salary": row[2],
                    "created_at": row[3]
                }
                for row in rows
            ]


# Глобальный экземпляр базы данных
db = Database()