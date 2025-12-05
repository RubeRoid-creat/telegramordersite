"""Обработчики команд и сообщений бота"""
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import Database
import os

router = Router()
db = Database()

MAIN_GROUP_ID = int(os.getenv("MAIN_GROUP_ID", "0"))


class OrderStates(StatesGroup):
    """Состояния для создания заявки"""
    waiting_address = State()
    waiting_date = State()
    waiting_time = State()
    waiting_phone = State()
    waiting_device_type = State()
    waiting_problem = State()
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


@router.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    await message.answer(
        "Добро пожаловать! Используйте /new_order для создания новой заявки."
    )


@router.message(Command("new_order"))
async def cmd_new_order(message: Message, state: FSMContext):
    """Начало создания новой заявки"""
    await state.set_state(OrderStates.waiting_address)
    await message.answer("Введите адрес:")


@router.message(OrderStates.waiting_address)
async def process_address(message: Message, state: FSMContext):
    """Обработка адреса"""
    await state.update_data(address=message.text)
    await state.set_state(OrderStates.waiting_date)
    await message.answer("Введите дату (например, 2024-01-15):")


@router.message(OrderStates.waiting_date)
async def process_date(message: Message, state: FSMContext):
    """Обработка даты"""
    await state.update_data(date=message.text)
    await state.set_state(OrderStates.waiting_time)
    await message.answer("Введите время (например, 14:00):")


@router.message(OrderStates.waiting_time)
async def process_time(message: Message, state: FSMContext):
    """Обработка времени"""
    await state.update_data(time=message.text)
    await state.set_state(OrderStates.waiting_phone)
    await message.answer("Введите номер телефона:")


@router.message(OrderStates.waiting_phone)
async def process_phone(message: Message, state: FSMContext):
    """Обработка телефона"""
    await state.update_data(phone=message.text)
    await state.set_state(OrderStates.waiting_device_type)
    await message.answer("Введите тип техники:")


@router.message(OrderStates.waiting_device_type)
async def process_device_type(message: Message, state: FSMContext):
    """Обработка типа техники"""
    await state.update_data(device_type=message.text)
    await state.set_state(OrderStates.waiting_problem)
    await message.answer("Опишите проблему:")


@router.message(OrderStates.waiting_problem)
async def process_problem(message: Message, state: FSMContext):
    """Обработка проблемы и выбор чатов для рассылки"""
    await state.update_data(problem=message.text)
    await state.set_state(OrderStates.waiting_chat_selection)
    
    # Получаем список чатов мастеров
    master_chats = await db.get_master_chats()
    
    if not master_chats:
        await message.answer("Нет доступных чатов мастеров. Добавьте чаты через /add_master")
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
            text="Завершить выбор",
            callback_data="finish_chat_selection"
        )
    ])
    
    await message.answer(
        "Выберите чаты для рассылки заявки:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )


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
    
    await state.update_data(selected_chats=selected_chats)
    await callback.answer(f"Выбрано чатов: {len(selected_chats)}")


@router.callback_query(F.data == "finish_chat_selection")
async def finish_chat_selection(callback: CallbackQuery, state: FSMContext, bot: Bot):
    """Завершение выбора чатов и создание заявки"""
    data = await state.get_data()
    selected_chats = data.get("selected_chats", [])
    
    if not selected_chats:
        await callback.answer("Выберите хотя бы один чат!", show_alert=True)
        return
    
    # Создаем заявку в БД
    order_id = await db.create_order(
        address=data['address'],
        date=data['date'],
        time=data['time'],
        phone=data['phone'],
        device_type=data['device_type'],
        problem=data['problem']
    )
    
    # Формируем текст заявки
    order_text = (
        f"📋 Новая заявка #{order_id}\n\n"
        f"📍 Адрес: {data['address']}\n"
        f"📅 Дата: {data['date']}\n"
        f"🕐 Время: {data['time']}\n"
        f"📞 Телефон: {data['phone']}\n"
        f"🔧 Тип техники: {data['device_type']}\n"
        f"❓ Проблема: {data['problem']}\n"
    )
    
    # Создаем кнопку "Принял"
    accept_keyboard = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text="✅ Принял",
            callback_data=f"accept_order_{order_id}"
        )
    ]])
    
    # Отправляем заявку в выбранные чаты
    for chat_id in selected_chats:
        try:
            await bot.send_message(
                chat_id=chat_id,
                text=order_text,
                reply_markup=accept_keyboard
            )
        except Exception as e:
            print(f"Ошибка отправки в чат {chat_id}: {e}")
    
    # Отправляем уведомление в основную группу
    if MAIN_GROUP_ID:
        try:
            await bot.send_message(
                chat_id=MAIN_GROUP_ID,
                text=f"✅ Заявка #{order_id} отправлена в {len(selected_chats)} чат(ов)"
            )
        except Exception as e:
            print(f"Ошибка отправки в основную группу: {e}")
    
    await callback.message.edit_text("✅ Заявка создана и отправлена!")
    await state.clear()


@router.callback_query(F.data.startswith("accept_order_"))
async def accept_order(callback: CallbackQuery, bot: Bot):
    """Обработка принятия заявки мастером"""
    order_id = int(callback.data.replace("accept_order_", ""))
    
    # Обновляем статус заявки
    await db.update_order_status(
        order_id=order_id,
        status="accepted",
        master_chat_id=callback.message.chat.id,
        master_username=callback.from_user.username
    )
    
    # Уведомляем основную группу
    if MAIN_GROUP_ID:
        order = await db.get_order(order_id)
        if order:
            notification = (
                f"✅ Заявка #{order_id} принята мастером\n"
                f"👤 Мастер: @{callback.from_user.username or 'не указан'}\n"
                f"📍 Адрес: {order['address']}"
            )
            try:
                await bot.send_message(chat_id=MAIN_GROUP_ID, text=notification)
            except Exception as e:
                print(f"Ошибка отправки уведомления: {e}")
    
    await callback.message.edit_text(
        f"✅ Вы приняли заявку #{order_id}\n\n"
        "Используйте /create_report для создания отчета."
    )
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


@router.message(ReportStates.waiting_order_id)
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


@router.message(ReportStates.waiting_completed_total)
async def process_completed_total(message: Message, state: FSMContext):
    """Обработка общей суммы для завершенного ремонта"""
    try:
        total = float(message.text)
        await state.update_data(total_amount=total)
        await state.set_state(ReportStates.waiting_completed_cost)
        await message.answer("Введите себестоимость:")
    except ValueError:
        await message.answer("Введите корректное число:")


@router.message(ReportStates.waiting_completed_cost)
async def process_completed_cost(message: Message, state: FSMContext, bot: Bot):
    """Обработка себестоимости и завершение отчета о завершении"""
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
        
        # Формируем текст отчета
        report_text = (
            f"✅ Отчет по заявке #{order_id}\n\n"
            f"Тип: Завершил\n"
            f"💰 Общая сумма: {data['total_amount']} руб.\n"
            f"💵 Себестоимость: {cost} руб.\n"
            f"📊 Прибыль: {data['total_amount'] - cost} руб."
        )
        
        # Отправляем в основную группу
        if MAIN_GROUP_ID:
            try:
                await bot.send_message(chat_id=MAIN_GROUP_ID, text=report_text)
            except Exception as e:
                print(f"Ошибка отправки отчета: {e}")
        
        await message.answer("✅ Отчет создан и отправлен в основную группу!")
        await state.clear()
    except ValueError:
        await message.answer("Введите корректное число:")


@router.message(ReportStates.waiting_long_agreed_amount)
async def process_long_agreed_amount(message: Message, state: FSMContext):
    """Обработка согласованной суммы для длительного ремонта"""
    try:
        amount = float(message.text)
        await state.update_data(agreed_amount=amount)
        await state.set_state(ReportStates.waiting_long_description)
        await message.answer("Опишите, что нужно сделать:")
    except ValueError:
        await message.answer("Введите корректное число:")


@router.message(ReportStates.waiting_long_description)
async def process_long_description(message: Message, state: FSMContext):
    """Обработка описания работ для длительного ремонта"""
    await state.update_data(work_description=message.text)
    await state.set_state(ReportStates.waiting_long_close_date)
    await message.answer("Введите дату закрытия (например, 2024-01-20):")


@router.message(ReportStates.waiting_long_close_date)
async def process_long_close_date(message: Message, state: FSMContext):
    """Обработка даты закрытия для длительного ремонта"""
    await state.update_data(close_date=message.text)
    await state.set_state(ReportStates.waiting_long_close_time)
    await message.answer("Введите время закрытия (например, 18:00):")


@router.message(ReportStates.waiting_long_close_time)
async def process_long_close_time(message: Message, state: FSMContext, bot: Bot):
    """Обработка времени закрытия и завершение отчета о длительном ремонте"""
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
    
    # Формируем текст отчета
    report_text = (
        f"⏳ Отчет по заявке #{order_id}\n\n"
        f"Тип: Длительный ремонт\n"
        f"💰 Согласованная сумма: {data['agreed_amount']} руб.\n"
        f"🔧 Что нужно сделать: {data['work_description']}\n"
        f"📅 Дата закрытия: {data['close_date']}\n"
        f"🕐 Время закрытия: {data['close_time']}"
    )
    
    # Отправляем в основную группу
    if MAIN_GROUP_ID:
        try:
            await bot.send_message(chat_id=MAIN_GROUP_ID, text=report_text)
        except Exception as e:
            print(f"Ошибка отправки отчета: {e}")
    
    await message.answer("✅ Отчет создан и отправлен в основную группу!")
    await state.clear()


@router.message(ReportStates.waiting_cancel_reason)
async def process_cancel_reason(message: Message, state: FSMContext, bot: Bot):
    """Обработка причины отмены"""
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
    
    # Формируем текст отчета
    report_text = (
        f"❌ Отчет по заявке #{order_id}\n\n"
        f"Тип: Отмена\n"
        f"📝 Причина: {data['cancel_reason']}"
    )
    
    # Отправляем в основную группу
    if MAIN_GROUP_ID:
        try:
            await bot.send_message(chat_id=MAIN_GROUP_ID, text=report_text)
        except Exception as e:
            print(f"Ошибка отправки отчета: {e}")
    
    await message.answer("✅ Отчет создан и отправлен в основную группу!")
    await state.clear()


@router.message(ReportStates.waiting_refusal_reason)
async def process_refusal_reason(message: Message, state: FSMContext, bot: Bot):
    """Обработка причины отказа"""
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
    
    # Формируем текст отчета
    report_text = (
        f"🚫 Отчет по заявке #{order_id}\n\n"
        f"Тип: Отказ\n"
        f"📝 Причина: {data['refusal_reason']}"
    )
    
    # Отправляем в основную группу
    if MAIN_GROUP_ID:
        try:
            await bot.send_message(chat_id=MAIN_GROUP_ID, text=report_text)
        except Exception as e:
            print(f"Ошибка отправки отчета: {e}")
    
    await message.answer("✅ Отчет создан и отправлен в основную группу!")
    await state.clear()


@router.message(Command("add_master"))
async def cmd_add_master(message: Message):
    """Добавление чата мастера"""
    chat_id = message.chat.id
    master_name = message.from_user.full_name
    
    await db.add_master_chat(chat_id, master_name)
    await message.answer(f"✅ Чат добавлен как чат мастера (ID: {chat_id})")

