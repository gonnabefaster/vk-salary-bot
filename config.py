# config.py
from dataclasses import dataclass
from pathlib import Path
import os
from dotenv import load_dotenv

# Загружаем .env файл если есть
load_dotenv()

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "salary_bot.db"


@dataclass(frozen=True)
class Config:
    """Конфигурация бота (замороженный датакласс для неизменяемости)"""
    # Токен из настроек сообщества VK
    VK_TOKEN: str = os.getenv("VK_TOKEN", "ВАШ_ТОКЕН_ЗДЕСЬ")
    
    # ID группы (опционально)
    GROUP_ID: int = int(os.getenv("GROUP_ID", "0"))
    
    # Финансовые параметры
    HOURLY_RATE: int = 500          # Ставка за час в рублях
    BONUS_PERCENT: int = 80         # Премия в процентах
    TAX_PERCENT: int = 11           # Налог в процентах
    
    # Настройки бота
    MAX_SHIFTS: int = 365           # Максимальное количество смен
    HISTORY_LIMIT: int = 10         # Сколько записей показывать в истории


# Создаём глобальный объект конфигурации
config = Config()

# Токен можно переопределить через переменную окружения
if not config.VK_TOKEN or config.VK_TOKEN == "ВАШ_ТОКЕН_ЗДЕСЬ":
    raise ValueError("❌ Не задан VK_TOKEN! Укажи токен в .env файле или в config.py")