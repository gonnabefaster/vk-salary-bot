# models.py
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Literal
from enum import Enum


class Step(str, Enum):
    """Этапы работы с ботом"""
    AWAITING_DIRECTION = "awaiting_direction"
    AWAITING_SHIFTS = "awaiting_shifts"


@dataclass
class UserState:
    """Состояние пользователя"""
    user_id: int
    step: Step
    direction: Optional[str] = None
    shifts: Optional[int] = None
    
    def reset(self):
        """Сбросить состояние"""
        self.step = Step.AWAITING_DIRECTION
        self.direction = None
        self.shifts = None
    
    def to_dict(self) -> dict:
        """Преобразовать в словарь для хранения"""
        return {
            "user_id": self.user_id,
            "step": self.step.value,
            "direction": self.direction,
            "shifts": self.shifts
        }


@dataclass
class SalaryCalculation:
    """Результат расчёта зарплаты"""
    direction: str
    shifts: int
    hours_per_shift: float
    hourly_rate: int
    base_salary: float
    bonus: float
    gross_salary: float
    tax: float
    net_salary: float
    
    def format_result(self) -> str:
        """Форматирование результата для отправки пользователю"""
        return (
            f"💰 **Расчёт зарплаты**\n\n"
            f"📌 Направление: **{self.direction}**\n"
            f"🔄 Смен: **{self.shifts}**\n"
            f"⏱ Часов за смену: **{self.hours_per_shift} ч.**\n"
            f"💰 Ставка: **{self.hourly_rate} ₽/час**\n\n"
            f"📊 Базовая зарплата: **{self.base_salary:,.0f} ₽**\n"
            f"🎉 Премия (80%): **+{self.bonus:,.0f} ₽**\n"
            f"{'─' * 30}\n"
            f"💵 Начислено (до налогов): **{self.gross_salary:,.0f} ₽**\n"
            f"📉 Налог (11%): **-{self.tax:,.0f} ₽**\n"
            f"{'─' * 30}\n"
            f"💎 **Итого к выдаче: {self.net_salary:,.0f} ₽**"
        )