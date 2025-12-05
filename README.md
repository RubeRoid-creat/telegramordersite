# Telegram Order Bot

Телеграм-бот для управления заявками на ремонт бытовой техники.

## Функционал

### Основные возможности:
- ✅ Создание заявок на ремонт
- ✅ Отправка заявок в чаты мастеров
- ✅ Принятие заявок мастерами
- ✅ Создание отчетов (завершение, длительный ремонт, отмена, отказ)
- ✅ Просмотр списка заявок и истории
- ✅ Уведомления в основную группу
- ✅ База данных SQLite

### Типы отчетов:
1. **Завершил** - указывается общая сумма и себестоимость
2. **Длительный ремонт** - согласованная сумма, описание работ, дата и время закрытия
3. **Отмена** - причина отмены
4. **Отказ** - причина отказа

## Быстрый старт

### Локальная разработка

1. Клонируйте репозиторий:
```bash
git clone https://github.com/RubeRoid-creat/telegramordersite.git
cd telegramordersite
```

2. Создайте виртуальное окружение:
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows
```

3. Установите зависимости:
```bash
pip install -r requirements.txt
```

4. Настройте переменные окружения:
```bash
cp env.example .env
# Отредактируйте .env и укажите BOT_TOKEN и MAIN_GROUP_ID
```

5. Запустите бота:
```bash
python main.py
```

### Развертывание на сервере

Для автоматической установки на сервере используйте скрипт:

```bash
# На сервере (Ubuntu/Debian)
git clone https://github.com/RubeRoid-creat/telegramordersite.git
cd telegramordersite
chmod +x install.sh
./install.sh
```

Полная инструкция по развертыванию: [DEPLOY.md](DEPLOY.md)

## Настройка бота

### 1. Создайте бота в Telegram

1. Откройте [@BotFather](https://t.me/BotFather)
2. Отправьте `/newbot`
3. Следуйте инструкциям и получите токен

### 2. Настройте Privacy Mode

1. Откройте [@BotFather](https://t.me/BotFather)
2. Отправьте `/mybots`
3. Выберите вашего бота
4. **Bot Settings** → **Group Privacy** → **Turn off**

### 3. Добавьте бота в группы

1. Создайте основную группу (для уведомлений)
2. Добавьте бота в группу и **сделайте его админом**
3. Создайте группы для каждого мастера
4. Добавьте бота в группы мастеров и **сделайте его админом**

### 4. Получите ID групп

Отправьте любое сообщение в группу и откройте:
```
https://api.telegram.org/bot<BOT_TOKEN>/getUpdates
```

Найдите `"chat":{"id":-1234567890}` - это ID группы (отрицательное число).

### 5. Зарегистрируйте чаты мастеров

В каждой группе мастера отправьте команду:
```
/add_master
```

## Команды бота

### Для всех пользователей:
- `/start` - Запуск бота и показ меню
- `/new_order` - Создать новую заявку
- `/orders` - Список всех заявок
- `/cancel` - Отменить текущую операцию

### Для мастеров:
- `/create_report` - Создать отчет по заявке
- `/add_master` - Зарегистрировать чат как чат мастера (в группе)

## Структура проекта

```
telegramordersite/
├── main.py              # Точка входа
├── handlers.py          # Обработчики сообщений и команд
├── database.py          # Работа с базой данных
├── requirements.txt     # Зависимости Python
├── .env                 # Конфигурация (не в git)
├── env.example          # Пример конфигурации
├── orders.db            # База данных SQLite (создаётся автоматически)
├── DEPLOY.md            # Инструкция по развертыванию
├── install.sh           # Скрипт автоматической установки
└── update.sh            # Скрипт обновления
```

## Обновление на сервере

```bash
cd ~/projects/telegramordersite
./update.sh
```

или вручную:

```bash
sudo systemctl stop orderbot.service
git pull origin main
source venv/bin/activate
pip install -r requirements.txt
sudo systemctl start orderbot.service
```

## Управление на сервере

```bash
# Статус бота
sudo systemctl status orderbot.service

# Просмотр логов
sudo journalctl -u orderbot.service -f

# Перезапуск
sudo systemctl restart orderbot.service

# Остановка
sudo systemctl stop orderbot.service

# Запуск
sudo systemctl start orderbot.service
```

## Резервное копирование

Автоматическое резервное копирование настраивается при установке (каждый день в 3:00).

Ручное резервное копирование:
```bash
~/backup_bot.sh
```

Резервные копии хранятся в `~/bot_backups/` и автоматически удаляются через 7 дней.

## Технологии

- **Python 3.9+**
- **aiogram 3.x** - асинхронная библиотека для Telegram Bot API
- **aiosqlite** - асинхронная работа с SQLite
- **python-dotenv** - управление переменными окружения

## Устранение проблем

### Бот не видит сообщения в группе

1. Убедитесь, что бот является **админом** группы
2. Проверьте Privacy Mode в @BotFather (должен быть **выключен**)
3. Проверьте, что `MAIN_GROUP_ID` в `.env` правильный

### Бот не запускается

```bash
# Проверьте логи
sudo journalctl -u orderbot.service -n 100

# Проверьте конфигурацию
cat .env

# Проверьте зависимости
source venv/bin/activate
pip install -r requirements.txt
```

### Ошибка SSL

На некоторых серверах может возникнуть ошибка SSL. Бот автоматически пытается использовать `SECLEVEL=1` для обхода проблемы.

## Разработка

### Требования для разработки

- Python 3.9+
- Git

### Запуск в режиме разработки

```bash
# Активируйте виртуальное окружение
source venv/bin/activate

# Запустите с отладочными логами
python main.py
```

### Структура базы данных

**Таблица `orders`:**
- id, full_text, address, date, time, phone, device_type, problem
- status (new, accepted, completed, cancelled, refused, long_repair)
- master_chat_id, master_username, created_at

**Таблица `master_chats`:**
- id, chat_id, master_name, is_active

**Таблица `reports`:**
- id, order_id, report_type, total_amount, cost_price, agreed_amount
- work_description, close_date, close_time, cancel_reason, refusal_reason, created_at

**Таблица `order_master_chats`:**
- id, order_id, master_chat_id, sent_at

## Лицензия

MIT License

## Автор

RubeRoid-creat

## Поддержка

При возникновении проблем:
1. Проверьте [DEPLOY.md](DEPLOY.md)
2. Проверьте логи: `sudo journalctl -u orderbot.service -f`
3. Создайте Issue на GitHub
