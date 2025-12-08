"""Обработчики команд и сообщений бота"""
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import Database
from dotenv import load_dotenv
import os
import sys

# Загружаем переменные окружения ПЕРЕД их использованием
load_dotenv()

router = Router()
db = Database()


def safe_print(*args, **kwargs):
    """Безопасный вывод с обработкой ошибок кодировки для Windows"""
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        # Преобразуем все аргументы в строки и удаляем проблемные символы
        safe_args = []
        for arg in args:
            if isinstance(arg, str):
                # Кодируем в ASCII, заменяя проблемные символы на '?'
                try:
                    # Пытаемся кодировать в cp1251 с заменой
                    arg = arg.encode('cp1251', errors='replace').decode('cp1251')
                except (UnicodeEncodeError, UnicodeDecodeError):
                    # Если и это не работает, используем только ASCII
                    arg = arg.encode('ascii', errors='replace').decode('ascii')
            safe_args.append(str(arg))
        print(*safe_args, **kwargs)

# Middleware для отладки - логируем все входящие сообщения
@router.message.middleware()
async def debug_middleware(handler, event, data):
    """Middleware для отладки - логируем все сообщения"""
    message = event
    state = data.get("state")
    if state:
        current_state = await state.get_state()
        safe_print(f"DEBUG MIDDLEWARE: Получено сообщение - текст: {message.text}, состояние: {current_state}, chat_id: {message.chat.id}")
        # Проверяем, соответствует ли состояние ожидаемому
        if current_state:
            state_str = str(current_state)
            if "waiting_order_data" in state_str:
                safe_print(f"DEBUG MIDDLEWARE: ⚠️ Состояние waiting_order_data обнаружено! Обработчик должен сработать.")
    else:
        safe_print(f"DEBUG MIDDLEWARE: Получено сообщение - текст: {message.text}, состояние: None, chat_id: {message.chat.id}")
    
    # Продолжаем обработку и логируем результат
    try:
        # Получаем информацию о том, какой обработчик будет вызван
        handler_name = getattr(handler, '__name__', 'unknown')
        handler_qualname = getattr(handler, '__qualname__', 'unknown')
        safe_print(f"DEBUG MIDDLEWARE: Вызывается обработчик: {handler_name} ({handler_qualname})")
        
        # Если состояние waiting_order_data, проверяем, что это правильный обработчик
        if state:
            current_state = await state.get_state()
            if current_state and "waiting_order_data" in str(current_state):
                safe_print(f"DEBUG MIDDLEWARE: 🔍 Состояние waiting_order_data активно, вызывается обработчик: {handler_name}")
                if handler_name != "process_order_data" and handler_name != "call":
                    safe_print(f"DEBUG MIDDLEWARE: ⚠️ ВНИМАНИЕ! Состояние waiting_order_data, но вызывается {handler_name} вместо process_order_data!")
                    safe_print(f"DEBUG MIDDLEWARE: Это означает, что обработчик состояния не перехватил сообщение!")
        
        result = await handler(event, data)
        
        # Проверяем, был ли обработан обработчик состояния
        if state:
            current_state_after = await state.get_state()
            state_str_after = str(current_state_after) if current_state_after else None
            
            if current_state_after and "waiting_order_data" in state_str_after:
                safe_print(f"DEBUG MIDDLEWARE: ⚠️ Состояние waiting_order_data все еще активно после обработки!")
                safe_print(f"DEBUG MIDDLEWARE: Обработчик {handler_name} не обработал сообщение в состоянии waiting_order_data")
                safe_print(f"DEBUG MIDDLEWARE: Текст сообщения: {message.text}")
            else:
                safe_print(f"DEBUG MIDDLEWARE: ✅ Состояние изменилось или очищено после обработки {handler_name}")
            
            safe_print(f"DEBUG MIDDLEWARE: Обработчик {handler_name} вернул результат для текста: {message.text}")
        return result
    except Exception as e:
        safe_print(f"DEBUG MIDDLEWARE: Ошибка в обработчике {handler_name} для текста {message.text}: {e}")
        import traceback
        traceback.print_exc()
        raise

# Получаем ID основной группы
_main_group_id = os.getenv("MAIN_GROUP_ID", "0")
try:
    # Убираем пробелы и проверяем значение
    _main_group_id = _main_group_id.strip() if _main_group_id else "0"
    if _main_group_id and _main_group_id != "0":
        MAIN_GROUP_ID = int(_main_group_id)
    else:
        MAIN_GROUP_ID = 0
except (ValueError, TypeError) as e:
    MAIN_GROUP_ID = 0
    safe_print(f"⚠️ Предупреждение: MAIN_GROUP_ID не установлен или имеет неверное значение: {_main_group_id}")
    safe_print(f"   Ошибка: {e}")

if MAIN_GROUP_ID:
    safe_print(f"✅ MAIN_GROUP_ID установлен: {MAIN_GROUP_ID}")
else:
    safe_print("⚠️ MAIN_GROUP_ID не установлен. Уведомления в основную группу не будут отправляться.")


async def is_main_group(message: Message) -> bool:
    """Проверка, является ли чат основной группой"""
    return message.chat.id == MAIN_GROUP_ID


async def is_master_chat(message: Message) -> bool:
    """Проверка, является ли чат чатом мастера"""
    if MAIN_GROUP_ID and message.chat.id == MAIN_GROUP_ID:
        return False
    return await db.is_master_chat(message.chat.id)


def get_main_menu() -> ReplyKeyboardMarkup:
    """Создание главного меню"""
    keyboard = [
        [KeyboardButton(text="📋 Список заявок")],
        [KeyboardButton(text="➕ Создать новую заявку")],
        [KeyboardButton(text="✔️ Завершенные заявки")],
        [KeyboardButton(text="⏳ Заявки на длительном ремонте")],
        [KeyboardButton(text="👥 Список мастеров")]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)


async def get_master_menu() -> ReplyKeyboardMarkup:
    """Создание меню для мастера"""
    keyboard = [
        [KeyboardButton(text="📋 Мои заявки")],
        [KeyboardButton(text="✔️ Завершенные заявки")],
        [KeyboardButton(text="⏳ Заявки на длительном ремонте")]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)


class OrderStates(StatesGroup):
    """Состояния для создания заявки"""
    waiting_order_data = State()
    waiting_chat_selection = State()


class ReportStates(StatesGroup):
    """Состояния для создания отчета"""
    waiting_report_type = State()
    waiting_order_id = State()
    waiting_completed_total = State()
    waiting_completed_cost = State()
    waiting_long_agreed_amount = State()
    waiting_long_description = State()
    waiting_long_close_date = State()
    waiting_long_close_time = State()
    waiting_cancel_reason = State()
    waiting_refusal_reason = State()


# Обработчик команды /cancel - должен быть ПЕРВЫМ, чтобы команды обрабатывались до состояний
@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    """Отмена текущей операции"""
    current_state = await state.get_state()
    if current_state:
        await state.clear()
        await message.answer("Операция отменена.", reply_markup=get_main_menu())
    else:
        await message.answer("Нет активной операции для отмены.", reply_markup=get_main_menu())


# Обработчик состояния создания заявки перемещен после обработчиков кнопок меню
# (см. ниже после обработчика menu_my_orders)


@router.message(Command("new_order"))
async def cmd_new_order(message: Message, state: FSMContext):
    """Начало создания новой заявки"""
    # Мастера не могут создавать заявки
    chat_id = message.chat.id
    is_master = await db.is_master_chat(chat_id)
    if is_master:
        await message.answer(
            "Мастера не могут создавать заявки. Используйте меню '📋 Мои заявки' для работы с заявками.",
            reply_markup=await get_master_menu()
        )
        return
    
    # Устанавливаем состояние
    await state.set_state(OrderStates.waiting_order_data)
    
    # Проверяем, что состояние установлено
    current_state = await state.get_state()
    safe_print(f"DEBUG: cmd_new_order - состояние установлено: {current_state}")
    safe_print(f"DEBUG: OrderStates.waiting_order_data = {OrderStates.waiting_order_data}")
    safe_print(f"DEBUG: Состояния совпадают: {current_state == OrderStates.waiting_order_data}")
    safe_print(f"DEBUG: Состояния совпадают (строка): {str(current_state) == str(OrderStates.waiting_order_data)}")
    
    await message.answer(
        "Отправьте сообщение с заявкой (скопируйте и отправьте текст заявки):\n\n"
        "Используйте /cancel для отмены.",
        reply_markup=get_main_menu()
    )


# Обработчик состояния создания заявки - регистрируем ПЕРЕД обработчиками кнопок меню
# чтобы он имел приоритет при обработке сообщений в состоянии waiting_order_data
# ВАЖНО: Этот обработчик должен быть зарегистрирован ПЕРВЫМ среди обработчиков текстовых сообщений
@router.message(StateFilter(OrderStates.waiting_order_data))
async def process_order_data(message: Message, state: FSMContext):
    """Обработка данных заявки - просто сохраняем текст сообщения"""
    safe_print(f"DEBUG: process_order_data вызван! Текст: {message.text}, chat_id: {message.chat.id}")
    current_state = await state.get_state()
    safe_print(f"DEBUG: process_order_data - текущее состояние: {current_state}")
    
    # Дополнительная проверка состояния для надежности
    if not current_state:
        safe_print(f"DEBUG: process_order_data - ВНИМАНИЕ! Состояние None, но StateFilter пропустил!")
        return
    
    state_str = str(current_state)
    if "waiting_order_data" not in state_str:
        safe_print(f"DEBUG: process_order_data - ВНИМАНИЕ! Состояние не waiting_order_data: {state_str}")
        return
    
    # Проверяем, что это текстовое сообщение
    if not message.text:
        safe_print(f"DEBUG: process_order_data - не текстовое сообщение, игнорируем")
        return
    
    # Игнорируем команды (кроме /cancel, который обрабатывается отдельно)
    if message.text.startswith('/'):
        if message.text != '/cancel' and not message.text.startswith('/cancel@'):
            await message.answer(
                "Пожалуйста, отправьте текст заявки, а не команду.\n\n"
                "Используйте /cancel для отмены создания заявки."
            )
        return
    
    # Обрабатываем нажатия кнопок меню - напоминаем пользователю отправить текст заявки
    menu_buttons = ["📋 Список заявок", "➕ Создать новую заявку", "✔️ Завершенные заявки", 
                    "⏳ Заявки на длительном ремонте", "👥 Список мастеров", "📋 Мои заявки"]
    if message.text in menu_buttons:
        safe_print(f"DEBUG: process_order_data - перехвачено нажатие кнопки меню: {message.text}")
        await message.answer(
            "Вы уже в процессе создания заявки. Пожалуйста, отправьте текст заявки или используйте /cancel для отмены."
        )
        return
    
    if not message.text or not message.text.strip():
        await message.answer("Пожалуйста, отправьте текстовое сообщение с заявкой.")
        return
    
    # Сохраняем полный текст сообщения как заявку
    try:
        order_id = await db.create_order(full_text=message.text.strip())
        safe_print(f"✅ Заявка #{order_id} создана")
    except Exception as e:
        safe_print(f"❌ Ошибка создания заявки: {e}")
        import traceback
        traceback.print_exc()
        await message.answer("Произошла ошибка при создании заявки. Попробуйте еще раз.")
        return
    
    await state.update_data(order_id=order_id)
    await state.set_state(OrderStates.waiting_chat_selection)
    
    # Получаем список чатов мастеров
    master_chats = await db.get_master_chats()
    
    if not master_chats:
        await message.answer(
            f"✅ Заявка #{order_id} создана!\n\n"
            "Нет доступных чатов мастеров. Добавьте чаты через /add_master, "
            "затем используйте /orders для отправки заявки.",
            reply_markup=get_main_menu()
        )
        await state.clear()
        return
    
    # Создаем клавиатуру с выбором чатов
    keyboard = []
    for chat in master_chats:
        chat_name = chat.get('master_name', f"Чат {chat['chat_id']}")
        keyboard.append([
            InlineKeyboardButton(
                text=chat_name,
                callback_data=f"select_chat_{chat['chat_id']}"
            )
        ])
    
    keyboard.append([
        InlineKeyboardButton(
            text="Отправить во все чаты",
            callback_data="select_chat_all"
        )
    ])
    
    keyboard.append([
        InlineKeyboardButton(
            text="Сохранить без отправки",
            callback_data="save_without_send"
        )
    ])
    
    await message.answer(
        f"✅ Заявка #{order_id} создана!\n\n"
        "Выберите чаты для отправки:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )


@router.message(
    F.text == "➕ Создать новую заявку",
    ~StateFilter(ReportStates.waiting_completed_total),
    ~StateFilter(ReportStates.waiting_completed_cost),
    ~StateFilter(ReportStates.waiting_long_agreed_amount),
    ~StateFilter(ReportStates.waiting_long_description),
    ~StateFilter(ReportStates.waiting_long_close_date),
    ~StateFilter(ReportStates.waiting_long_close_time),
    ~StateFilter(ReportStates.waiting_cancel_reason),
    ~StateFilter(ReportStates.waiting_refusal_reason),
    ~StateFilter(ReportStates.waiting_order_id),
    ~StateFilter(OrderStates.waiting_order_data),  # НЕ срабатывать, если уже в процессе создания заявки
    ~StateFilter(OrderStates.waiting_chat_selection)
)
async def menu_new_order(message: Message, state: FSMContext):
    """Обработчик кнопки меню - создать новую заявку"""
    safe_print(f"DEBUG: menu_new_order вызван, состояние: {await state.get_state()}")
    
    # Дополнительная проверка состояния для надежности
    current_state = await state.get_state()
    if current_state and "waiting_order_data" in str(current_state):
        safe_print(f"DEBUG: menu_new_order - игнорируем, состояние уже waiting_order_data")
        await message.answer("Вы уже в процессе создания заявки. Отправьте текст заявки или используйте /cancel для отмены.")
        return
    
    # Мастера не могут создавать заявки
    chat_id = message.chat.id
    is_master = await db.is_master_chat(chat_id)
    if is_master:
        await message.answer(
            "Мастера не могут создавать заявки. Используйте меню '📋 Мои заявки' для работы с заявками.",
            reply_markup=await get_master_menu()
        )
        return
    
    await cmd_new_order(message, state)


# Обработчики состояний отчетов - регистрируем ПЕРЕД обработчиками кнопок меню
@router.message(StateFilter(ReportStates.waiting_order_id))
async def process_order_id(message: Message, state: FSMContext):
    """Обработка номера заявки"""
    try:
        order_id = int(message.text)
        order = await db.get_order(order_id)
        if not order:
            await message.answer("Заявка не найдена. Введите корректный номер:")
            return
        
        await state.update_data(order_id=order_id)
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Завершил", callback_data="report_completed")],
            [InlineKeyboardButton(text="⏳ Длительный ремонт", callback_data="report_long")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="report_cancel")],
            [InlineKeyboardButton(text="🚫 Отказ", callback_data="report_refusal")]
        ])
        
        await message.answer(
            f"Заявка #{order_id} найдена.\nВыберите тип отчета:",
            reply_markup=keyboard
        )
        await state.set_state(ReportStates.waiting_report_type)
    except ValueError:
        await message.answer("Введите корректный номер заявки:")


@router.message(StateFilter(ReportStates.waiting_completed_total))
async def process_completed_total(message: Message, state: FSMContext):
    """Обработка общей суммы для завершенного ремонта"""
    # Игнорируем кнопки меню
    menu_buttons = ["📋 Мои заявки", "➕ Создать новую заявку", "✔️ Завершенные заявки", 
                    "⏳ Заявки на длительном ремонте", "👥 Список мастеров", "📋 Список заявок"]
    if message.text in menu_buttons:
        await message.answer("Пожалуйста, введите число или используйте /cancel для отмены.")
        return
    
    try:
        total = float(message.text)
        await state.update_data(total_amount=total)
        await state.set_state(ReportStates.waiting_completed_cost)
        await message.answer("Введите себестоимость:")
    except ValueError:
        await message.answer("Введите корректное число:")


@router.message(StateFilter(ReportStates.waiting_completed_cost))
async def process_completed_cost(message: Message, state: FSMContext, bot: Bot):
    """Обработка себестоимости и завершение отчета о завершении"""
    # Игнорируем кнопки меню
    menu_buttons = ["📋 Мои заявки", "➕ Создать новую заявку", "✔️ Завершенные заявки", 
                    "⏳ Заявки на длительном ремонте", "👥 Список мастеров", "📋 Список заявок"]
    if message.text in menu_buttons:
        await message.answer("Пожалуйста, введите число или используйте /cancel для отмены.")
        return
    
    try:
        cost = float(message.text)
        data = await state.get_data()
        order_id = data['order_id']
        
        # Создаем отчет
        await db.create_report(
            order_id=order_id,
            report_type="completed",
            total_amount=data['total_amount'],
            cost_price=cost
        )
        
        # Обновляем статус заявки
        await db.update_order_status(order_id, "completed")
        
        # Получаем информацию о мастере
        order = await db.get_order(order_id)
        master_name = order.get('master_username', 'Неизвестный мастер') if order else 'Неизвестный мастер'
        
        # Формируем текст отчета
        report_text = (
            f"📋 Отчет по заявке №{order_id}\n\n"
            f"Тип: Завершил\n"
            f"👤 Мастер: @{master_name}\n"
            f"💰 Общая сумма: {data['total_amount']} руб.\n"
            f"💵 Себестоимость: {cost} руб.\n"
            f"📊 Прибыль: {data['total_amount'] - cost} руб."
        )
        
        # Отправляем в основную группу
        if MAIN_GROUP_ID:
            try:
                await bot.send_message(chat_id=MAIN_GROUP_ID, text=report_text)
                safe_print(f"✅ Отчет по заявке №{order_id} отправлен в основную группу {MAIN_GROUP_ID}")
            except Exception as e:
                safe_print(f"❌ Ошибка отправки отчета в основную группу {MAIN_GROUP_ID}: {e}")
                safe_print(f"   Тип ошибки: {type(e).__name__}")
                import traceback
                traceback.print_exc()
        
        # Определяем, какое меню показывать
        chat_id = message.chat.id
        is_master = await db.is_master_chat(chat_id)
        
        if is_master:
            await message.answer(
                "✅ Отчет создан и отправлен в основную группу!",
                reply_markup=await get_master_menu()
            )
        else:
            await message.answer(
                "✅ Отчет создан и отправлен в основную группу!",
                reply_markup=get_main_menu()
            )
        await state.clear()
    except ValueError:
        await message.answer("Введите корректное число:")


@router.message(StateFilter(ReportStates.waiting_long_agreed_amount))
async def process_long_agreed_amount(message: Message, state: FSMContext):
    """Обработка согласованной суммы для длительного ремонта"""
    # Игнорируем кнопки меню
    menu_buttons = ["📋 Мои заявки", "➕ Создать новую заявку", "✔️ Завершенные заявки", 
                    "⏳ Заявки на длительном ремонте", "👥 Список мастеров", "📋 Список заявок"]
    if message.text in menu_buttons:
        await message.answer("Пожалуйста, введите число или используйте /cancel для отмены.")
        return
    
    try:
        amount = float(message.text)
        await state.update_data(agreed_amount=amount)
        await state.set_state(ReportStates.waiting_long_description)
        await message.answer("Опишите, что нужно сделать:")
    except ValueError:
        await message.answer("Введите корректное число:")


@router.message(StateFilter(ReportStates.waiting_long_description))
async def process_long_description(message: Message, state: FSMContext):
    """Обработка описания работ для длительного ремонта"""
    # Игнорируем кнопки меню
    menu_buttons = ["📋 Мои заявки", "➕ Создать новую заявку", "✔️ Завершенные заявки", 
                    "⏳ Заявки на длительном ремонте", "👥 Список мастеров", "📋 Список заявок"]
    if message.text in menu_buttons:
        await message.answer("Пожалуйста, введите описание или используйте /cancel для отмены.")
        return
    
    await state.update_data(work_description=message.text)
    await state.set_state(ReportStates.waiting_long_close_date)
    await message.answer("Введите дату закрытия (например, 2024-01-20):")


@router.message(StateFilter(ReportStates.waiting_long_close_date))
async def process_long_close_date(message: Message, state: FSMContext):
    """Обработка даты закрытия для длительного ремонта"""
    # Игнорируем кнопки меню
    menu_buttons = ["📋 Мои заявки", "➕ Создать новую заявку", "✔️ Завершенные заявки", 
                    "⏳ Заявки на длительном ремонте", "👥 Список мастеров", "📋 Список заявок"]
    if message.text in menu_buttons:
        await message.answer("Пожалуйста, введите дату или используйте /cancel для отмены.")
        return
    
    await state.update_data(close_date=message.text)
    await state.set_state(ReportStates.waiting_long_close_time)
    await message.answer("Введите время закрытия (например, 18:00):")


@router.message(StateFilter(ReportStates.waiting_long_close_time))
async def process_long_close_time(message: Message, state: FSMContext, bot: Bot):
    """Обработка времени закрытия и завершение отчета о длительном ремонте"""
    # Игнорируем кнопки меню
    menu_buttons = ["📋 Мои заявки", "➕ Создать новую заявку", "✔️ Завершенные заявки", 
                    "⏳ Заявки на длительном ремонте", "👥 Список мастеров", "📋 Список заявок"]
    if message.text in menu_buttons:
        await message.answer("Пожалуйста, введите время или используйте /cancel для отмены.")
        return
    
    await state.update_data(close_time=message.text)
    data = await state.get_data()
    order_id = data['order_id']
    
    # Создаем отчет
    await db.create_report(
        order_id=order_id,
        report_type="long",
        agreed_amount=data['agreed_amount'],
        work_description=data['work_description'],
        close_date=data['close_date'],
        close_time=data['close_time']
    )
    
    # Обновляем статус заявки
    await db.update_order_status(order_id, "long_repair")
    
    # Получаем информацию о мастере
    order = await db.get_order(order_id)
    master_name = order.get('master_username', 'Неизвестный мастер') if order else 'Неизвестный мастер'
    
    # Формируем текст отчета
    report_text = (
        f"📋 Отчет по заявке №{order_id}\n\n"
        f"Тип: Длительный ремонт\n"
        f"👤 Мастер: @{master_name}\n"
        f"💰 Согласованная сумма: {data['agreed_amount']} руб.\n"
        f"🔧 Что нужно сделать: {data['work_description']}\n"
        f"📅 Дата закрытия: {data['close_date']}\n"
        f"🕐 Время закрытия: {data['close_time']}"
    )
    
    # Отправляем в основную группу
    if MAIN_GROUP_ID:
        try:
            await bot.send_message(chat_id=MAIN_GROUP_ID, text=report_text)
            safe_print(f"✅ Отчет по заявке №{order_id} отправлен в основную группу {MAIN_GROUP_ID}")
        except Exception as e:
            safe_print(f"❌ Ошибка отправки отчета в основную группу {MAIN_GROUP_ID}: {e}")
            safe_print(f"   Тип ошибки: {type(e).__name__}")
            import traceback
            traceback.print_exc()
    
    # Определяем, какое меню показывать
    chat_id = message.chat.id
    is_master = await db.is_master_chat(chat_id)
    
    if is_master:
        await message.answer(
            "✅ Отчет создан и отправлен в основную группу!",
            reply_markup=await get_master_menu()
        )
    else:
        await message.answer(
            "✅ Отчет создан и отправлен в основную группу!",
            reply_markup=get_main_menu()
        )
    await state.clear()


@router.message(StateFilter(ReportStates.waiting_cancel_reason))
async def process_cancel_reason(message: Message, state: FSMContext, bot: Bot):
    """Обработка причины отмены"""
    # Игнорируем кнопки меню
    menu_buttons = ["📋 Мои заявки", "➕ Создать новую заявку", "✔️ Завершенные заявки", 
                    "⏳ Заявки на длительном ремонте", "👥 Список мастеров", "📋 Список заявок"]
    if message.text in menu_buttons:
        await message.answer("Пожалуйста, введите причину или используйте /cancel для отмены.")
        return
    
    await state.update_data(cancel_reason=message.text)
    data = await state.get_data()
    order_id = data['order_id']
    
    # Создаем отчет
    await db.create_report(
        order_id=order_id,
        report_type="cancel",
        cancel_reason=data['cancel_reason']
    )
    
    # Обновляем статус заявки
    await db.update_order_status(order_id, "cancelled")
    
    # Получаем информацию о мастере
    order = await db.get_order(order_id)
    master_name = order.get('master_username', 'Неизвестный мастер') if order else 'Неизвестный мастер'
    
    # Формируем текст отчета
    report_text = (
        f"📋 Отчет по заявке №{order_id}\n\n"
        f"Тип: Отмена\n"
        f"👤 Мастер: @{master_name}\n"
        f"📝 Причина: {data['cancel_reason']}"
    )
    
    # Отправляем в основную группу
    if MAIN_GROUP_ID:
        try:
            await bot.send_message(chat_id=MAIN_GROUP_ID, text=report_text)
            safe_print(f"✅ Отчет по заявке №{order_id} отправлен в основную группу {MAIN_GROUP_ID}")
        except Exception as e:
            safe_print(f"❌ Ошибка отправки отчета в основную группу {MAIN_GROUP_ID}: {e}")
            safe_print(f"   Тип ошибки: {type(e).__name__}")
            import traceback
            traceback.print_exc()
    
    # Определяем, какое меню показывать
    chat_id = message.chat.id
    is_master = await db.is_master_chat(chat_id)
    
    if is_master:
        await message.answer(
            "✅ Отчет создан и отправлен в основную группу!",
            reply_markup=await get_master_menu()
        )
    else:
        await message.answer(
            "✅ Отчет создан и отправлен в основную группу!",
            reply_markup=get_main_menu()
        )
    await state.clear()


@router.message(StateFilter(ReportStates.waiting_refusal_reason))
async def process_refusal_reason(message: Message, state: FSMContext, bot: Bot):
    """Обработка причины отказа"""
    # Игнорируем кнопки меню
    menu_buttons = ["📋 Мои заявки", "➕ Создать новую заявку", "✔️ Завершенные заявки", 
                    "⏳ Заявки на длительном ремонте", "👥 Список мастеров", "📋 Список заявок"]
    if message.text in menu_buttons:
        await message.answer("Пожалуйста, введите причину или используйте /cancel для отмены.")
        return
    
    await state.update_data(refusal_reason=message.text)
    data = await state.get_data()
    order_id = data['order_id']
    
    # Создаем отчет
    await db.create_report(
        order_id=order_id,
        report_type="refusal",
        refusal_reason=data['refusal_reason']
    )
    
    # Обновляем статус заявки
    await db.update_order_status(order_id, "refused")
    
    # Получаем информацию о мастере
    order = await db.get_order(order_id)
    master_name = order.get('master_username', 'Неизвестный мастер') if order else 'Неизвестный мастер'
    
    # Формируем текст отчета
    report_text = (
        f"📋 Отчет по заявке №{order_id}\n\n"
        f"Тип: Отказ\n"
        f"👤 Мастер: @{master_name}\n"
        f"📝 Причина: {data['refusal_reason']}"
    )
    
    # Отправляем в основную группу
    if MAIN_GROUP_ID:
        try:
            await bot.send_message(chat_id=MAIN_GROUP_ID, text=report_text)
            safe_print(f"✅ Отчет по заявке №{order_id} отправлен в основную группу {MAIN_GROUP_ID}")
        except Exception as e:
            safe_print(f"❌ Ошибка отправки отчета в основную группу {MAIN_GROUP_ID}: {e}")
            safe_print(f"   Тип ошибки: {type(e).__name__}")
            import traceback
            traceback.print_exc()
    
    # Определяем, какое меню показывать
    chat_id = message.chat.id
    is_master = await db.is_master_chat(chat_id)
    
    if is_master:
        await message.answer(
            "✅ Отчет создан и отправлен в основную группу!",
            reply_markup=await get_master_menu()
        )
    else:
        await message.answer(
            "✅ Отчет создан и отправлен в основную группу!",
            reply_markup=get_main_menu()
        )
    await state.clear()


@router.callback_query(F.data.startswith("select_chat_"))
async def process_chat_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора чата"""
    data = await state.get_data()
    selected_chats = data.get("selected_chats", [])
    
    chat_id_str = callback.data.replace("select_chat_", "")
    
    if chat_id_str == "all":
        master_chats = await db.get_master_chats()
        selected_chats = [chat['chat_id'] for chat in master_chats]
    else:
        chat_id = int(chat_id_str)
        if chat_id not in selected_chats:
            selected_chats.append(chat_id)
        else:
            selected_chats.remove(chat_id)
    
    await state.update_data(selected_chats=selected_chats)
    await callback.answer(f"Выбрано чатов: {len(selected_chats)}")


@router.callback_query(F.data == "save_without_send")
async def save_without_send(callback: CallbackQuery, state: FSMContext):
    """Сохранение заявки без отправки"""
    data = await state.get_data()
    order_id = data.get('order_id')
    
    await callback.message.edit_text(f"✅ Заявка #{order_id} сохранена!\nИспользуйте /orders для управления заявками.")
    await state.clear()


@router.callback_query(F.data.startswith("send_order_"))
async def send_order_to_chats(callback: CallbackQuery, state: FSMContext, bot: Bot):
    """Отправка заявки в выбранные чаты"""
    order_id = int(callback.data.replace("send_order_", ""))
    data = await state.get_data()
    selected_chats = data.get("selected_chats", [])
    
    if not selected_chats:
        await callback.answer("Выберите хотя бы один чат!", show_alert=True)
        return
    
    order = await db.get_order(order_id)
    if not order:
        await callback.answer("Заявка не найдена!", show_alert=True)
        return
    
    # Формируем текст заявки из полного текста
    full_text = order.get('full_text', '')
    if not full_text:
        # Для старых заявок без full_text формируем из отдельных полей
        full_text = (
            f"📍 Адрес: {order.get('address', '')}\n"
            f"📅 Дата: {order.get('date', '')}\n"
            f"🕐 Время: {order.get('time', '')}\n"
            f"📞 Телефон: {order.get('phone', '')}\n"
            f"🔧 Тип техники: {order.get('device_type', '')}\n"
            f"❓ Проблема: {order.get('problem', '')}"
        )
    
    order_text = f"📋 Новая заявка #{order_id}\n\n{full_text}"
    
    # Создаем кнопку "Принял"
    accept_keyboard = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text="✅ Принял",
            callback_data=f"accept_order_{order_id}"
        )
    ]])
    
    # Отправляем заявку в выбранные чаты
    sent_count = 0
    for chat_id in selected_chats:
        try:
            await bot.send_message(
                chat_id=chat_id,
                text=order_text,
                reply_markup=accept_keyboard
            )
            # Сохраняем информацию о том, что заявка была отправлена в этот чат
            await db.add_order_to_master_chat(order_id, chat_id)
            sent_count += 1
        except Exception as e:
            safe_print(f"Ошибка отправки в чат {chat_id}: {e}")
    
    # Отправляем уведомление в основную группу
    if MAIN_GROUP_ID and sent_count > 0:
        try:
            await bot.send_message(
                chat_id=MAIN_GROUP_ID,
                text=f"✅ Заявка #{order_id} отправлена в {sent_count} чат(ов)"
            )
            safe_print(f"✅ Уведомление о заявке №{order_id} отправлено в основную группу {MAIN_GROUP_ID}")
        except Exception as e:
            safe_print(f"❌ Ошибка отправки уведомления в основную группу {MAIN_GROUP_ID}: {e}")
            safe_print(f"   Тип ошибки: {type(e).__name__}")
            import traceback
            traceback.print_exc()
    
    await callback.message.edit_text(f"✅ Заявка #{order_id} отправлена в {sent_count} чат(ов)!")
    # Отправляем сообщение с меню в личный чат пользователя
    try:
        await bot.send_message(
            chat_id=callback.from_user.id,
            text="Используйте меню для дальнейшей работы:",
            reply_markup=get_main_menu()
        )
    except:
        pass
    await state.clear()


def format_orders_list(orders: list, title: str) -> tuple:
    """Форматирование списка заявок для отображения"""
    if not orders:
        return None, None
    
    # Показываем последние 10 заявок
    recent_orders = orders[:10]
    
    keyboard = []
    for order in recent_orders:
        status_emoji = {
            'new': '🆕',
            'accepted': '✅',
            'completed': '✔️',
            'cancelled': '❌',
            'refused': '🚫',
            'long_repair': '⏳'
        }.get(order['status'], '📋')
        
        # Получаем текст для отображения
        display_text = ""
        if order.get('address'):
            display_text = order['address'][:30]
        elif order.get('full_text'):
            display_text = order['full_text'][:30]
        else:
            display_text = "Без описания"
        
        keyboard.append([
            InlineKeyboardButton(
                text=f"{status_emoji} Заявка #{order['id']} - {display_text}",
                callback_data=f"view_order_{order['id']}"
            )
        ])
    
    text = f"{title} (показано {len(recent_orders)} из {len(orders)}):"
    return text, InlineKeyboardMarkup(inline_keyboard=keyboard)


@router.message(Command("orders"))
async def cmd_orders(message: Message):
    """Показать список заявок"""
    orders = await db.get_all_orders()
    
    if not orders:
        await message.answer("Нет заявок.", reply_markup=get_main_menu())
        return
    
    text, keyboard = format_orders_list(orders, "📋 Список заявок")
    await message.answer(text, reply_markup=keyboard)


@router.message(
    F.text == "📋 Список заявок",
    ~StateFilter(ReportStates.waiting_completed_total),
    ~StateFilter(ReportStates.waiting_completed_cost),
    ~StateFilter(ReportStates.waiting_long_agreed_amount),
    ~StateFilter(ReportStates.waiting_long_description),
    ~StateFilter(ReportStates.waiting_long_close_date),
    ~StateFilter(ReportStates.waiting_long_close_time),
    ~StateFilter(ReportStates.waiting_cancel_reason),
    ~StateFilter(ReportStates.waiting_refusal_reason),
    ~StateFilter(ReportStates.waiting_order_id),
    ~StateFilter(OrderStates.waiting_order_data),
    ~StateFilter(OrderStates.waiting_chat_selection)
)
async def menu_orders(message: Message, state: FSMContext):
    """Обработчик кнопки меню - список заявок"""
    # Если это мастер, перенаправляем на "Мои заявки"
    chat_id = message.chat.id
    is_master = await db.is_master_chat(chat_id)
    if is_master:
        await menu_my_orders(message, state)
        return
    
    await cmd_orders(message)


@router.message(
    F.text == "✔️ Завершенные заявки",
    ~StateFilter(ReportStates.waiting_completed_total),
    ~StateFilter(ReportStates.waiting_completed_cost),
    ~StateFilter(ReportStates.waiting_long_agreed_amount),
    ~StateFilter(ReportStates.waiting_long_description),
    ~StateFilter(ReportStates.waiting_long_close_date),
    ~StateFilter(ReportStates.waiting_long_close_time),
    ~StateFilter(ReportStates.waiting_cancel_reason),
    ~StateFilter(ReportStates.waiting_refusal_reason),
    ~StateFilter(ReportStates.waiting_order_id),
    ~StateFilter(OrderStates.waiting_order_data),
    ~StateFilter(OrderStates.waiting_chat_selection)
)
async def menu_completed_orders(message: Message, state: FSMContext):
    """Обработчик кнопки меню - завершенные заявки"""
    chat_id = message.chat.id
    is_master = await db.is_master_chat(chat_id)
    
    if is_master:
        # Для мастера показываем только его завершенные заявки
        all_master_orders = await db.get_master_orders(chat_id)
        orders = [o for o in all_master_orders if o.get('status') == 'completed']
        
        if not orders:
            await message.answer(
                "У вас нет завершенных заявок.",
                reply_markup=await get_master_menu()
            )
            return
        
        text, keyboard = format_orders_list(orders, "✔️ Завершенные заявки")
        await message.answer(text, reply_markup=keyboard)
    else:
        # Для обычных пользователей показываем все завершенные заявки
        orders = await db.get_all_orders(status="completed")
        
        if not orders:
            await message.answer("Нет завершенных заявок.", reply_markup=get_main_menu())
            return
        
        text, keyboard = format_orders_list(orders, "✔️ Завершенные заявки")
        await message.answer(text, reply_markup=keyboard)


@router.message(
    F.text == "⏳ Заявки на длительном ремонте",
    ~StateFilter(ReportStates.waiting_completed_total),
    ~StateFilter(ReportStates.waiting_completed_cost),
    ~StateFilter(ReportStates.waiting_long_agreed_amount),
    ~StateFilter(ReportStates.waiting_long_description),
    ~StateFilter(ReportStates.waiting_long_close_date),
    ~StateFilter(ReportStates.waiting_long_close_time),
    ~StateFilter(ReportStates.waiting_cancel_reason),
    ~StateFilter(ReportStates.waiting_refusal_reason),
    ~StateFilter(ReportStates.waiting_order_id),
    ~StateFilter(OrderStates.waiting_order_data),
    ~StateFilter(OrderStates.waiting_chat_selection)
)
async def menu_long_repair_orders(message: Message, state: FSMContext):
    """Обработчик кнопки меню - заявки на длительном ремонте"""
    chat_id = message.chat.id
    is_master = await db.is_master_chat(chat_id)
    
    if is_master:
        # Для мастера показываем только его заявки на длительном ремонте
        all_master_orders = await db.get_master_orders(chat_id)
        orders = [o for o in all_master_orders if o.get('status') == 'long_repair']
        
        if not orders:
            await message.answer(
                "У вас нет заявок на длительном ремонте.",
                reply_markup=await get_master_menu()
            )
            return
        
        text, keyboard = format_orders_list(orders, "⏳ Заявки на длительном ремонте")
        await message.answer(text, reply_markup=keyboard)
    else:
        # Для обычных пользователей показываем все заявки на длительном ремонте
        orders = await db.get_all_orders(status="long_repair")
        
        if not orders:
            await message.answer("Нет заявок на длительном ремонте.", reply_markup=get_main_menu())
            return
        
        text, keyboard = format_orders_list(orders, "⏳ Заявки на длительном ремонте")
        await message.answer(text, reply_markup=keyboard)


@router.message(
    F.text == "👥 Список мастеров",
    ~StateFilter(ReportStates.waiting_completed_total),
    ~StateFilter(ReportStates.waiting_completed_cost),
    ~StateFilter(ReportStates.waiting_long_agreed_amount),
    ~StateFilter(ReportStates.waiting_long_description),
    ~StateFilter(ReportStates.waiting_long_close_date),
    ~StateFilter(ReportStates.waiting_long_close_time),
    ~StateFilter(ReportStates.waiting_cancel_reason),
    ~StateFilter(ReportStates.waiting_refusal_reason),
    ~StateFilter(ReportStates.waiting_order_id),
    ~StateFilter(OrderStates.waiting_order_data),
    ~StateFilter(OrderStates.waiting_chat_selection)
)
async def menu_masters(message: Message, state: FSMContext):
    """Обработчик кнопки меню - список мастеров"""
    master_chats = await db.get_master_chats()
    
    if not master_chats:
        await message.answer(
            "Нет добавленных мастеров.\n\n"
            "Используйте /add_master в чате мастера для добавления.",
            reply_markup=get_main_menu()
        )
        return
    
    masters_text = "👥 Список мастеров:\n\n"
    for i, chat in enumerate(master_chats, 1):
        chat_name = chat.get('master_name', f"Чат {chat['chat_id']}")
        status = "✅ Активен" if chat.get('is_active', 1) else "❌ Неактивен"
        masters_text += f"{i}. {chat_name}\n   ID: {chat['chat_id']}\n   {status}\n\n"
    
    await message.answer(masters_text, reply_markup=get_main_menu())


@router.message(
    F.text == "📋 Мои заявки",
    ~StateFilter(ReportStates.waiting_completed_total),
    ~StateFilter(ReportStates.waiting_completed_cost),
    ~StateFilter(ReportStates.waiting_long_agreed_amount),
    ~StateFilter(ReportStates.waiting_long_description),
    ~StateFilter(ReportStates.waiting_long_close_date),
    ~StateFilter(ReportStates.waiting_long_close_time),
    ~StateFilter(ReportStates.waiting_cancel_reason),
    ~StateFilter(ReportStates.waiting_refusal_reason),
    ~StateFilter(ReportStates.waiting_order_id),
    ~StateFilter(OrderStates.waiting_order_data),
    ~StateFilter(OrderStates.waiting_chat_selection)
)
async def menu_my_orders(message: Message, state: FSMContext):
    """Обработчик кнопки меню - мои заявки (для мастеров)"""
    chat_id = message.chat.id
    
    # Проверяем, является ли чат чатом мастера
    is_master = await db.is_master_chat(chat_id)
    if not is_master:
        await message.answer(
            "Эта функция доступна только для мастеров.",
            reply_markup=get_main_menu()
        )
        return
    
    # Получаем заявки мастера
    orders = await db.get_master_orders(chat_id)
    
    if not orders:
        await message.answer(
            "У вас пока нет принятых заявок.",
            reply_markup=await get_master_menu()
        )
        return
    
    # Формируем список заявок
    keyboard = []
    for order in orders[:10]:  # Показываем последние 10
        status_emoji = {
            'new': '🆕',
            'accepted': '✅',
            'completed': '✔️',
            'cancelled': '❌',
            'refused': '🚫',
            'long_repair': '⏳'
        }.get(order['status'], '📋')
        
        # Получаем текст для отображения
        display_text = ""
        if order.get('address'):
            display_text = order['address'][:30]
        elif order.get('full_text'):
            display_text = order['full_text'][:30]
        else:
            display_text = "Без описания"
        
        keyboard.append([
            InlineKeyboardButton(
                text=f"{status_emoji} Заявка #{order['id']} - {display_text}",
                callback_data=f"view_master_order_{order['id']}"
            )
        ])
    
    await message.answer(
        f"📋 Мои заявки (показано {len(orders[:10])} из {len(orders)}):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )




@router.callback_query(F.data.startswith("view_order_"))
async def view_order(callback: CallbackQuery, state: FSMContext):
    """Просмотр заявки и меню управления"""
    order_id = int(callback.data.replace("view_order_", ""))
    order = await db.get_order(order_id)
    
    if not order:
        await callback.answer("Заявка не найдена!", show_alert=True)
        return
    
    status_text = {
        'new': 'Новая',
        'accepted': 'Принята',
        'completed': 'Завершена',
        'cancelled': 'Отменена',
        'refused': 'Отказ',
        'long_repair': 'Длительный ремонт'
    }.get(order['status'], order['status'])
    
    # Формируем текст заявки
    full_text = order.get('full_text', '')
    if full_text:
        # Используем полный текст заявки
        order_text = f"📋 Заявка #{order_id}\n\n{full_text}\n\n📊 Статус: {status_text}\n"
    else:
        # Для старых заявок без full_text формируем из отдельных полей
        order_text = (
            f"📋 Заявка #{order_id}\n\n"
            f"📍 Адрес: {order.get('address', '')}\n"
            f"📅 Дата: {order.get('date', '')}\n"
            f"🕐 Время: {order.get('time', '')}\n"
            f"📞 Телефон: {order.get('phone', '')}\n"
            f"🔧 Тип техники: {order.get('device_type', '')}\n"
            f"❓ Проблема: {order.get('problem', '')}\n"
            f"📊 Статус: {status_text}\n"
        )
    
    if order.get('master_username'):
        order_text += f"👤 Мастер: @{order['master_username']}\n"
    
    # Меню управления заявкой
    keyboard = []
    
    # Кнопка отправки заявки
    if order['status'] == 'new':
        keyboard.append([
            InlineKeyboardButton(
                text="📤 Отправить заявку",
                callback_data=f"select_chats_for_order_{order_id}"
            )
        ])
    
    keyboard.append([
        InlineKeyboardButton(
            text="🔙 Назад к списку",
            callback_data="back_to_orders"
        )
    ])
    
    await callback.message.edit_text(
        order_text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("view_master_order_"))
async def view_master_order(callback: CallbackQuery, bot: Bot):
    """Просмотр заявки мастером с возможностью создания отчета"""
    order_id = int(callback.data.replace("view_master_order_", ""))
    order = await db.get_order(order_id)
    
    if not order:
        await callback.answer("Заявка не найдена!", show_alert=True)
        return
    
    # Проверяем, что заявка принадлежит этому мастеру
    if order.get('master_chat_id') != callback.message.chat.id:
        await callback.answer("Это не ваша заявка!", show_alert=True)
        return
    
    status_text = {
        'new': 'Новая',
        'accepted': 'Принята',
        'completed': 'Завершена',
        'cancelled': 'Отменена',
        'refused': 'Отказ',
        'long_repair': 'Длительный ремонт'
    }.get(order['status'], order['status'])
    
    # Формируем текст заявки
    full_text = order.get('full_text', '')
    if full_text:
        order_text = f"📋 Заявка #{order_id}\n\n{full_text}\n\n📊 Статус: {status_text}\n"
    else:
        order_text = (
            f"📋 Заявка #{order_id}\n\n"
            f"📍 Адрес: {order.get('address', '')}\n"
            f"📅 Дата: {order.get('date', '')}\n"
            f"🕐 Время: {order.get('time', '')}\n"
            f"📞 Телефон: {order.get('phone', '')}\n"
            f"🔧 Тип техники: {order.get('device_type', '')}\n"
            f"❓ Проблема: {order.get('problem', '')}\n"
            f"📊 Статус: {status_text}\n"
        )
    
    # Меню для мастера
    keyboard = []
    
    # Кнопка создания отчета (если заявка принята или на длительном ремонте)
    if order['status'] in ['accepted', 'long_repair']:
        keyboard.append([
            InlineKeyboardButton(
                text="📝 Создать отчет",
                callback_data=f"create_report_for_{order_id}"
            )
        ])
    
    keyboard.append([
        InlineKeyboardButton(
            text="🔙 Назад к моим заявкам",
            callback_data="back_to_my_orders"
        )
    ])
    
    await callback.message.edit_text(
        order_text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("create_report_for_"))
async def create_report_for_order(callback: CallbackQuery, state: FSMContext):
    """Начало создания отчета для конкретной заявки"""
    order_id = int(callback.data.replace("create_report_for_", ""))
    
    # Проверяем заявку
    order = await db.get_order(order_id)
    if not order:
        await callback.answer("Заявка не найдена!", show_alert=True)
        return
    
    await state.update_data(order_id=order_id)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Завершил", callback_data="report_completed")],
        [InlineKeyboardButton(text="⏳ Длительный ремонт", callback_data="report_long")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="report_cancel")],
        [InlineKeyboardButton(text="🚫 Отказ", callback_data="report_refusal")]
    ])
    
    await callback.message.edit_text(
        f"Заявка #{order_id}\nВыберите тип отчета:",
        reply_markup=keyboard
    )
    await state.set_state(ReportStates.waiting_report_type)
    await callback.answer()


@router.callback_query(F.data == "back_to_my_orders")
async def back_to_my_orders(callback: CallbackQuery, bot: Bot):
    """Возврат к списку заявок мастера"""
    chat_id = callback.message.chat.id
    orders = await db.get_master_orders(chat_id)
    
    if not orders:
        await callback.message.edit_text(
            "У вас пока нет принятых заявок.",
            reply_markup=None
        )
        try:
            await bot.send_message(
                chat_id=chat_id,
                text="Используйте меню:",
                reply_markup=await get_master_menu()
            )
        except:
            pass
        return
    
    keyboard = []
    for order in orders[:10]:
        status_emoji = {
            'new': '🆕',
            'accepted': '✅',
            'completed': '✔️',
            'cancelled': '❌',
            'refused': '🚫',
            'long_repair': '⏳'
        }.get(order['status'], '📋')
        
        display_text = ""
        if order.get('address'):
            display_text = order['address'][:30]
        elif order.get('full_text'):
            display_text = order['full_text'][:30]
        else:
            display_text = "Без описания"
        
        keyboard.append([
            InlineKeyboardButton(
                text=f"{status_emoji} Заявка #{order['id']} - {display_text}",
                callback_data=f"view_master_order_{order['id']}"
            )
        ])
    
    await callback.message.edit_text(
        f"📋 Мои заявки (показано {len(orders[:10])} из {len(orders)}):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )


@router.callback_query(F.data.startswith("select_chats_for_order_"))
async def select_chats_for_order(callback: CallbackQuery, state: FSMContext):
    """Выбор чатов для отправки заявки"""
    order_id = int(callback.data.replace("select_chats_for_order_", ""))
    
    await state.update_data(order_id=order_id, selected_chats=[])
    
    # Получаем список чатов мастеров
    master_chats = await db.get_master_chats()
    
    if not master_chats:
        await callback.answer("Нет доступных чатов мастеров!", show_alert=True)
        return
    
    # Создаем клавиатуру с выбором чатов
    keyboard = []
    for chat in master_chats:
        chat_name = chat.get('master_name', f"Чат {chat['chat_id']}")
        keyboard.append([
            InlineKeyboardButton(
                text=f"☐ {chat_name}",
                callback_data=f"toggle_chat_{chat['chat_id']}"
            )
        ])
    
    keyboard.append([
        InlineKeyboardButton(
            text="✅ Выбрать все",
            callback_data="select_all_chats"
        )
    ])
    
    keyboard.append([
        InlineKeyboardButton(
            text="📤 Отправить",
            callback_data=f"send_order_{order_id}"
        )
    ])
    
    keyboard.append([
        InlineKeyboardButton(
            text="🔙 Назад",
            callback_data=f"view_order_{order_id}"
        )
    ])
    
    await callback.message.edit_text(
        f"Выберите чаты для отправки заявки #{order_id}:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )


@router.callback_query(F.data.startswith("toggle_chat_"))
async def toggle_chat(callback: CallbackQuery, state: FSMContext):
    """Переключение выбора чата"""
    chat_id = int(callback.data.replace("toggle_chat_", ""))
    data = await state.get_data()
    selected_chats = data.get("selected_chats", [])
    
    if chat_id in selected_chats:
        selected_chats.remove(chat_id)
    else:
        selected_chats.append(chat_id)
    
    await state.update_data(selected_chats=selected_chats)
    
    # Обновляем клавиатуру
    master_chats = await db.get_master_chats()
    keyboard = []
    for chat in master_chats:
        chat_name = chat.get('master_name', f"Чат {chat['chat_id']}")
        is_selected = chat['chat_id'] in selected_chats
        checkbox = "☑️" if is_selected else "☐"
        keyboard.append([
            InlineKeyboardButton(
                text=f"{checkbox} {chat_name}",
                callback_data=f"toggle_chat_{chat['chat_id']}"
            )
        ])
    
    keyboard.append([
        InlineKeyboardButton(
            text="✅ Выбрать все",
            callback_data="select_all_chats"
        )
    ])
    
    order_id = data.get('order_id')
    keyboard.append([
        InlineKeyboardButton(
            text="📤 Отправить",
            callback_data=f"send_order_{order_id}"
        )
    ])
    
    keyboard.append([
        InlineKeyboardButton(
            text="🔙 Назад",
            callback_data=f"view_order_{order_id}"
        )
    ])
    
    await callback.message.edit_reply_markup(
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer(f"Выбрано: {len(selected_chats)}")


@router.callback_query(F.data == "select_all_chats")
async def select_all_chats(callback: CallbackQuery, state: FSMContext):
    """Выбор всех чатов"""
    master_chats = await db.get_master_chats()
    selected_chats = [chat['chat_id'] for chat in master_chats]
    await state.update_data(selected_chats=selected_chats)
    
    # Обновляем клавиатуру
    keyboard = []
    for chat in master_chats:
        chat_name = chat.get('master_name', f"Чат {chat['chat_id']}")
        keyboard.append([
            InlineKeyboardButton(
                text=f"☑️ {chat_name}",
                callback_data=f"toggle_chat_{chat['chat_id']}"
            )
        ])
    
    data = await state.get_data()
    order_id = data.get('order_id')
    
    keyboard.append([
        InlineKeyboardButton(
            text="✅ Выбрать все",
            callback_data="select_all_chats"
        )
    ])
    
    keyboard.append([
        InlineKeyboardButton(
            text="📤 Отправить",
            callback_data=f"send_order_{order_id}"
        )
    ])
    
    keyboard.append([
        InlineKeyboardButton(
            text="🔙 Назад",
            callback_data=f"view_order_{order_id}"
        )
    ])
    
    await callback.message.edit_reply_markup(
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer(f"Выбрано всех: {len(selected_chats)}")


@router.callback_query(F.data == "back_to_orders")
async def back_to_orders(callback: CallbackQuery):
    """Возврат к списку заявок"""
    orders = await db.get_all_orders()
    recent_orders = orders[:10]
    
    keyboard = []
    for order in recent_orders:
        status_emoji = {
            'new': '🆕',
            'accepted': '✅',
            'completed': '✔️',
            'cancelled': '❌',
            'refused': '🚫',
            'long_repair': '⏳'
        }.get(order['status'], '📋')
        
        # Получаем текст для отображения
        display_text = ""
        if order.get('address'):
            display_text = order['address'][:30]
        elif order.get('full_text'):
            display_text = order['full_text'][:30]
        else:
            display_text = "Без описания"
        
        keyboard.append([
            InlineKeyboardButton(
                text=f"{status_emoji} Заявка #{order['id']} - {display_text}",
                callback_data=f"view_order_{order['id']}"
            )
        ])
    
    await callback.message.edit_text(
        f"📋 Список заявок (показано {len(recent_orders)} из {len(orders)}):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )


@router.callback_query(F.data.startswith("accept_order_"))
async def accept_order(callback: CallbackQuery, bot: Bot):
    """Обработка принятия заявки мастером"""
    order_id = int(callback.data.replace("accept_order_", ""))
    master_chat_id = callback.message.chat.id
    
    # Получаем имя мастера
    master_name = callback.from_user.full_name or callback.from_user.username or "Неизвестный мастер"
    master_username = callback.from_user.username or "не указан"
    
    # Обновляем статус заявки
    await db.update_order_status(
        order_id=order_id,
        status="accepted",
        master_chat_id=master_chat_id,
        master_username=master_username
    )
    
    # Добавляем заявку в список заявок мастера (если её там еще нет)
    try:
        await db.add_order_to_master_chat(order_id, master_chat_id)
    except Exception as e:
        safe_print(f"Ошибка добавления заявки в список мастера: {e}")
    
    # Уведомляем основную группу
    if MAIN_GROUP_ID:
        try:
            notification = (
                f"✅ Заявка №{order_id} была принята мастером {master_name} (@{master_username})"
            )
            await bot.send_message(chat_id=MAIN_GROUP_ID, text=notification)
            safe_print(f"✅ Уведомление о принятии заявки №{order_id} отправлено в основную группу {MAIN_GROUP_ID}")
        except Exception as e:
            safe_print(f"❌ Ошибка отправки уведомления в основную группу {MAIN_GROUP_ID}: {e}")
            safe_print(f"   Тип ошибки: {type(e).__name__}")
            import traceback
            traceback.print_exc()
    
    await callback.message.edit_text(
        f"✅ Вы приняли заявку #{order_id}\n\n"
        "Используйте меню '📋 Мои заявки' для управления заявкой и создания отчета."
    )
    # Отправляем меню мастера
    try:
        await bot.send_message(
            chat_id=callback.from_user.id,
            text="Используйте меню для работы с заявками:",
            reply_markup=await get_master_menu()
        )
    except:
        pass
    await callback.answer("Заявка принята!")


@router.message(Command("create_report"))
async def cmd_create_report(message: Message, state: FSMContext):
    """Начало создания отчета"""
    await state.set_state(ReportStates.waiting_order_id)
    await message.answer("Введите номер заявки:")


@router.callback_query(F.data.startswith("report_"))
async def process_report_type(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора типа отчета"""
    report_type = callback.data.replace("report_", "")
    await state.update_data(report_type=report_type)
    
    if report_type == "completed":
        await callback.message.edit_text("Введите общую сумму:")
        await state.set_state(ReportStates.waiting_completed_total)
    elif report_type == "long":
        await callback.message.edit_text("Введите согласованную сумму:")
        await state.set_state(ReportStates.waiting_long_agreed_amount)
    elif report_type == "cancel":
        await callback.message.edit_text("Укажите причину отмены:")
        await state.set_state(ReportStates.waiting_cancel_reason)
    elif report_type == "refusal":
        await callback.message.edit_text("Укажите причину отказа:")
        await state.set_state(ReportStates.waiting_refusal_reason)
    
    await callback.answer()


@router.message(Command("add_master"))
async def cmd_add_master(message: Message, bot: Bot):
    """Добавление чата мастера"""
    chat_id = message.chat.id
    
    # Проверяем, не является ли это основной группой
    if MAIN_GROUP_ID and chat_id == MAIN_GROUP_ID:
        await message.answer(
            f"❌ Ошибка: Этот чат является основной группой (ID: {chat_id}).\n"
            f"Основная группа не может быть чатом мастера.\n\n"
            f"Если нужно удалить основную группу из списка мастеров, используйте:\n"
            f"/remove_master"
        )
        return
    
    # Получаем название чата
    if message.chat.type in ['group', 'supergroup']:
        chat_title = message.chat.title
    else:
        chat_title = message.from_user.full_name or f"Чат {chat_id}"
    
    await db.add_master_chat(chat_id, chat_title)
    await message.answer(
        f"✅ Чат '{chat_title}' добавлен как чат мастера (ID: {chat_id})",
        reply_markup=get_main_menu()
    )


@router.message(Command("remove_master"))
async def cmd_remove_master(message: Message, bot: Bot):
    """Удаление чата мастера"""
    chat_id = message.chat.id
    
    # Проверяем, является ли это чатом мастера
    is_master = await db.is_master_chat(chat_id)
    if not is_master:
        await message.answer(
            f"❌ Этот чат (ID: {chat_id}) не является чатом мастера."
        )
        return
    
    # Получаем название чата
    if message.chat.type in ['group', 'supergroup']:
        chat_title = message.chat.title
    else:
        chat_title = message.from_user.full_name or f"Чат {chat_id}"
    
    # Удаляем из списка мастеров
    await db.remove_master_chat(chat_id)
    
    # Определяем, какое меню показывать после удаления
    # Если это основная группа, показываем основное меню
    if MAIN_GROUP_ID and chat_id == MAIN_GROUP_ID:
        menu = get_main_menu()
        menu_text = f"✅ Чат '{chat_title}' (ID: {chat_id}) удален из списка мастеров.\n\nТеперь это основная группа."
    else:
        menu = get_main_menu()
        menu_text = f"✅ Чат '{chat_title}' (ID: {chat_id}) удален из списка мастеров."
    
    await message.answer(
        menu_text,
        reply_markup=menu
    )


@router.message(Command("menu", "start"))
async def cmd_menu(message: Message):
    """Обновление меню в зависимости от типа чата"""
    chat_id = message.chat.id
    
    # Проверяем, является ли это основной группой
    if MAIN_GROUP_ID and chat_id == MAIN_GROUP_ID:
        await message.answer(
            "📋 Главное меню основной группы:",
            reply_markup=get_main_menu()
        )
        return
    
    # Проверяем, является ли это чатом мастера
    is_master = await db.is_master_chat(chat_id)
    if is_master:
        await message.answer(
            "🔧 Меню мастера:",
            reply_markup=await get_master_menu()
        )
    else:
        await message.answer(
            "📋 Главное меню:",
            reply_markup=get_main_menu()
        )




# Универсальный обработчик для необработанных сообщений - должен быть ПОСЛЕДНИМ
@router.message(F.text)
async def debug_unhandled_text(message: Message, state: FSMContext):
    """Обработчик для необработанных текстовых сообщений"""
    current_state = await state.get_state()
    
    # Если есть активное состояние, проверяем его
    if current_state:
        state_str = str(current_state)
        safe_print(f"DEBUG: debug_unhandled_text - Сообщение не обработано, состояние: {current_state}, текст: {message.text}")
        
        # Если состояние waiting_order_data, но основной обработчик не сработал - обрабатываем здесь
        if "waiting_order_data" in state_str:
            safe_print(f"DEBUG: debug_unhandled_text - ⚠️ ВНИМАНИЕ! Состояние waiting_order_data, но process_order_data не сработал!")
            safe_print(f"DEBUG: debug_unhandled_text - Обрабатываем заявку в fallback обработчике")
            
            # Игнорируем команды и кнопки меню
            if message.text and message.text.startswith('/') and message.text != '/cancel':
                return
            menu_buttons = ["📋 Список заявок", "➕ Создать новую заявку", "✔️ Завершенные заявки", 
                            "⏳ Заявки на длительном ремонте", "👥 Список мастеров", "📋 Мои заявки"]
            if message.text in menu_buttons:
                return
            
            if not message.text or not message.text.strip():
                return
            
            # Создаем заявку
            try:
                order_id = await db.create_order(full_text=message.text.strip())
                safe_print(f"✅ Заявка #{order_id} создана через fallback обработчик")
                await state.update_data(order_id=order_id)
                await state.set_state(OrderStates.waiting_chat_selection)
                
                master_chats = await db.get_master_chats()
                if not master_chats:
                    await message.answer(
                        f"✅ Заявка #{order_id} создана!\n\n"
                        "Нет доступных чатов мастеров. Добавьте чаты через /add_master, "
                        "затем используйте /orders для отправки заявки.",
                        reply_markup=get_main_menu()
                    )
                    await state.clear()
                    return
                
                keyboard = []
                for chat in master_chats:
                    chat_name = chat.get('master_name', f"Чат {chat['chat_id']}")
                    keyboard.append([
                        InlineKeyboardButton(
                            text=chat_name,
                            callback_data=f"select_chat_{chat['chat_id']}"
                        )
                    ])
                
                keyboard.append([
                    InlineKeyboardButton(
                        text="Отправить во все чаты",
                        callback_data="select_chat_all"
                    )
                ])
                
                keyboard.append([
                    InlineKeyboardButton(
                        text="Сохранить без отправки",
                        callback_data="save_without_send"
                    )
                ])
                
                await message.answer(
                    f"✅ Заявка #{order_id} создана!\n\n"
                    "Выберите чаты для отправки:",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
                )
            except Exception as e:
                safe_print(f"❌ Ошибка создания заявки в fallback: {e}")
                import traceback
                traceback.print_exc()
            return
    
    # Для сообщений без активного состояния - просто игнорируем
    # Бот не должен отвечать на все сообщения в группе
    safe_print(f"DEBUG: debug_unhandled_text - Сообщение проигнорировано (нет активного состояния): {message.text}")
