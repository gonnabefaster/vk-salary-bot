# bot.py
import asyncio
from typing import Dict, Optional

from vkbottle import Keyboard, KeyboardButtonColor, Text
from vkbottle.bot import Bot, Message
from vkbottle.dispatch.rules import ABCRule

from config import config
from database import db
from models import UserState, Step, SalaryCalculation


class BotApp:
    """Класс приложения бота"""
    
    def __init__(self):
        self.bot = Bot(token=config.VK_TOKEN)
        self.states: Dict[int, UserState] = {}  # Хранилище состояний пользователей
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Регистрация всех обработчиков"""
        
        # --- Вспомогательные функции для клавиатур ---
        
        def get_directions_keyboard() -> Keyboard:
            """Клавиатура с направлениями"""
            keyboard = Keyboard(one_time=True, inline=False)
            
            # Получаем направления из базы
            import asyncio
            directions = asyncio.run(db.get_directions())
            
            for i, direction in enumerate(directions):
                if i % 2 == 0 and i > 0:
                    keyboard.row()
                keyboard.add(Text(direction), color=KeyboardButtonColor.PRIMARY)
            
            keyboard.row()
            keyboard.add(Text("❓ Помощь"), color=KeyboardButtonColor.SECONDARY)
            
            return keyboard
        
        def get_cancel_keyboard() -> Keyboard:
            """Клавиатура с отменой"""
            keyboard = Keyboard(one_time=True)
            keyboard.add(Text("🔙 Отмена"), color=KeyboardButtonColor.NEGATIVE)
            return keyboard
        
        def get_after_calc_keyboard() -> Keyboard:
            """Клавиатура после расчёта"""
            keyboard = Keyboard()
            keyboard.add(Text("🔄 Новый расчёт"), color=KeyboardButtonColor.PRIMARY)
            keyboard.row()
            keyboard.add(Text("📊 Мои расчёты"), color=KeyboardButtonColor.SECONDARY)
            return keyboard
        
        # --- Обработчики ---
        
        @self.bot.on.private_message(text=["start", "Начать", "🔄 Новый расчёт"])
        async def start_handler(message: Message):
            """Обработчик команды /start"""
            user_id = message.from_id
            
            # Создаём новое состояние
            self.states[user_id] = UserState(
                user_id=user_id,
                step=Step.AWAITING_DIRECTION
            )
            
            await message.answer(
                "👋 Привет! Я помогу рассчитать твою зарплату.\n\n"
                "Выбери направление работы из кнопок ниже:",
                keyboard=get_directions_keyboard()
            )
        
        @self.bot.on.private_message(text=["❓ Помощь", "Помощь", "help"])
        async def help_handler(message: Message):
            """Помощь"""
            await message.answer(
                "📖 **Как работает бот:**\n\n"
                "1. Выбери направление работы\n"
                "2. Введи количество отработанных смен\n"
                "3. Бот рассчитает зарплату с учётом:\n"
                f"   • Ставка: {config.HOURLY_RATE} ₽/час\n"
                f"   • Премия: {config.BONUS_PERCENT}%\n"
                f"   • Налог: {config.TAX_PERCENT}%\n\n"
                "Чтобы начать новый расчёт, отправь /start"
            )
        
        @self.bot.on.private_message(text=["🔙 Отмена"])
        async def cancel_handler(message: Message):
            """Отмена текущего действия"""
            user_id = message.from_id
            if user_id in self.states:
                del self.states[user_id]
            await message.answer(
                "❌ Действие отменено. Для нового расчёта отправь /start"
            )
        
        @self.bot.on.private_message(text=["📊 Мои расчёты"])
        async def history_handler(message: Message):
            """Показать историю расчётов"""
            user_id = message.from_id
            
            history = await db.get_history(user_id, config.HISTORY_LIMIT)
            
            if not history:
                await message.answer("📭 У тебя пока нет сохранённых расчётов.")
                return
            
            text = "📊 **Твои последние расчёты:**\n\n"
            for record in history:
                date = record["created_at"][:10]  # Только дата
                text += (
                    f"• {record['direction']} — "
                    f"{record['shifts']} смен → "
                    f"**{record['net_salary']:,.0f} ₽** ({date})\n"
                )
            
            await message.answer(text)
        
        # --- Основной обработчик сообщений ---
        
        @self.bot.on.private_message()
        async def handle_message(message: Message):
            """Обработка всех остальных сообщений"""
            user_id = message.from_id
            text = message.text.strip()
            
            # Если нет состояния - отправляем на старт
            if user_id not in self.states:
                self.states[user_id] = UserState(
                    user_id=user_id,
                    step=Step.AWAITING_DIRECTION
                )
                await message.answer(
                    "👋 Выбери направление работы из кнопок ниже:",
                    keyboard=get_directions_keyboard()
                )
                return
            
            state = self.states[user_id]
            
            # --- Шаг 1: Выбор направления ---
            if state.step == Step.AWAITING_DIRECTION:
                direction = text
                hours = await db.get_hours_per_shift(direction)
                
                # Проверяем с учётом регистра
                if hours is None:
                    directions = await db.get_directions()
                    for d in directions:
                        if d.lower() == direction.lower():
                            direction = d
                            hours = await db.get_hours_per_shift(direction)
                            break
                
                if hours is None:
                    await message.answer(
                        f"❌ Направление «{direction}» не найдено.\n"
                        "Пожалуйста, выбери одно из предложенных в кнопках.",
                        keyboard=get_directions_keyboard()
                    )
                    return
                
                # Сохраняем направление и переходим к шагу 2
                state.direction = direction
                state.step = Step.AWAITING_SHIFTS
                
                await message.answer(
                    f"✅ Выбрано: **{direction}**\n"
                    f"⏱ Часов за смену: **{hours} ч.**\n\n"
                    "Теперь введи **количество отработанных смен** "
                    f"(не больше {config.MAX_SHIFTS}):",
                    keyboard=get_cancel_keyboard()
                )
            
            # --- Шаг 2: Ввод количества смен ---
            elif state.step == Step.AWAITING_SHIFTS:
                try:
                    shifts = int(text)
                    if shifts <= 0:
                        raise ValueError("Количество смен должно быть положительным")
                    if shifts > config.MAX_SHIFTS:
                        await message.answer(
                            f"⚠️ Слишком много смен! Введи число от 1 до {config.MAX_SHIFTS}:",
                            keyboard=get_cancel_keyboard()
                        )
                        return
                except ValueError:
                    await message.answer(
                        "❌ Пожалуйста, введи целое положительное число (например, 22):",
                        keyboard=get_cancel_keyboard()
                    )
                    return
                
                # --- Расчёт зарплаты ---
                direction = state.direction
                hours = await db.get_hours_per_shift(direction)
                
                # Вычисляем
                base_salary = hours * shifts * config.HOURLY_RATE
                bonus = base_salary * (config.BONUS_PERCENT / 100)
                gross_salary = base_salary + bonus
                tax = gross_salary * (config.TAX_PERCENT / 100)
                net_salary = gross_salary - tax
                
                # Создаём объект расчёта
                calc = SalaryCalculation(
                    direction=direction,
                    shifts=shifts,
                    hours_per_shift=hours,
                    hourly_rate=config.HOURLY_RATE,
                    base_salary=base_salary,
                    bonus=bonus,
                    gross_salary=gross_salary,
                    tax=tax,
                    net_salary=net_salary
                )
                
                # Сохраняем в базу
                await db.save_calculation(user_id, calc)
                
                # Удаляем состояние
                del self.states[user_id]
                
                # Отправляем результат
                await message.answer(
                    calc.format_result(),
                    keyboard=get_after_calc_keyboard()
                )
    
    async def run(self):
        """Запуск бота"""
        print("🚀 Бот запущен...")
        print(f"📋 Ставка: {config.HOURLY_RATE} ₽/час")
        print(f"🎉 Премия: {config.BONUS_PERCENT}%")
        print(f"📉 Налог: {config.TAX_PERCENT}%")
        await self.bot.run_polling()


# --- Точка входа ---
if __name__ == "__main__":
    app = BotApp()
    asyncio.run(app.run())