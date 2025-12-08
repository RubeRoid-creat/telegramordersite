# Исправление ошибки status=203/EXEC

## Проблема

Ошибка `status=203/EXEC` означает, что systemd не может найти или выполнить файл Python в виртуальном окружении.

## Причины

1. **Виртуальное окружение не создано** или создано неправильно
2. **Python не установлен** в виртуальном окружении
3. **Нет прав на выполнение** файла Python
4. **Неправильный путь** к Python в файле службы

---

## Быстрое исправление

### Вариант 1: Использовать обновленный скрипт fix_service.sh

```bash
cd ~/projects/telegramordersite
git pull origin main
chmod +x fix_service.sh
./fix_service.sh
```

Скрипт автоматически:
- Проверит наличие виртуального окружения
- Создаст его, если отсутствует
- Проверит наличие Python
- Исправит права на выполнение
- Настроит службу

---

### Вариант 2: Исправить вручную

#### Шаг 1: Проверьте виртуальное окружение

```bash
cd ~/projects/telegramordersite

# Проверьте, существует ли venv
ls -la venv/bin/python3

# Если файла нет, создайте виртуальное окружение
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

#### Шаг 2: Проверьте путь к Python

```bash
# Узнайте полный путь к Python
which python3
# Или
ls -la ~/projects/telegramordersite/venv/bin/python3

# Должен быть примерно:
# /home/root/projects/telegramordersite/venv/bin/python3
```

#### Шаг 3: Проверьте права на выполнение

```bash
# Убедитесь, что Python имеет права на выполнение
chmod +x ~/projects/telegramordersite/venv/bin/python3

# Проверьте
ls -la ~/projects/telegramordersite/venv/bin/python3
# Должно быть: -rwxr-xr-x (x означает выполнение)
```

#### Шаг 4: Проверьте файл службы

```bash
# Откройте файл службы
sudo nano /etc/systemd/system/orderbot.service

# Убедитесь, что путь к Python правильный:
# ExecStart=/home/root/projects/telegramordersite/venv/bin/python3 main.py
# (замените root на ваше имя пользователя)

# Сохраните: Ctrl+O, Enter, Ctrl+X
```

#### Шаг 5: Перезапустите службу

```bash
sudo systemctl daemon-reload
sudo systemctl restart orderbot.service
sudo systemctl status orderbot.service
```

---

## Полная переустановка виртуального окружения

Если ничего не помогает, пересоздайте виртуальное окружение:

```bash
cd ~/projects/telegramordersite

# Остановите службу
sudo systemctl stop orderbot.service

# Удалите старое виртуальное окружение
rm -rf venv

# Создайте новое
python3 -m venv venv

# Активируйте
source venv/bin/activate

# Обновите pip
pip install --upgrade pip

# Установите зависимости
pip install -r requirements.txt

# Проверьте, что Python работает
python3 --version
which python3

# Запустите бота вручную для проверки
python3 main.py
# Если работает - остановите (Ctrl+C)

# Запустите службу
sudo systemctl start orderbot.service
sudo systemctl status orderbot.service
```

---

## Проверка работы

После исправления проверьте:

```bash
# 1. Статус службы
sudo systemctl status orderbot.service
# Должно быть: Active: active (running)

# 2. Логи
sudo journalctl -u orderbot.service -n 50
# Должны быть сообщения:
# [OK] База данных инициализирована
# [OK] MAIN_GROUP_ID установлен: ...
# [BOT] Бот запущен...

# 3. Проверьте процесс
ps aux | grep python3
# Должен быть процесс: python3 main.py
```

---

## Диагностика

Если проблема осталась, выполните диагностику:

```bash
# 1. Проверьте существование файлов
ls -la ~/projects/telegramordersite/venv/bin/python3
ls -la ~/projects/telegramordersite/main.py
ls -la ~/projects/telegramordersite/.env

# 2. Проверьте права доступа
ls -la ~/projects/telegramordersite/
ls -la ~/projects/telegramordersite/venv/bin/

# 3. Попробуйте запустить вручную
cd ~/projects/telegramordersite
source venv/bin/activate
python3 main.py

# 4. Проверьте версию Python
python3 --version
# Должна быть 3.9 или выше

# 5. Проверьте установленные пакеты
pip list
# Должны быть: aiogram, aiosqlite, python-dotenv и т.д.
```

---

## Частые проблемы

### Проблема: "python3: command not found"

**Решение:**
```bash
# Установите Python 3
sudo apt update
sudo apt install -y python3 python3-pip python3-venv
```

### Проблема: "No module named 'aiogram'"

**Решение:**
```bash
cd ~/projects/telegramordersite
source venv/bin/activate
pip install -r requirements.txt
```

### Проблема: "Permission denied"

**Решение:**
```bash
# Дайте права на выполнение
chmod +x ~/projects/telegramordersite/venv/bin/python3
chmod +x ~/projects/telegramordersite/venv/bin/*

# Проверьте права на директорию
chmod 755 ~/projects/telegramordersite
chmod 755 ~/projects/telegramordersite/venv
```

---

## Если ничего не помогает

1. **Проверьте логи systemd:**
   ```bash
   sudo journalctl -u orderbot.service -n 100 --no-pager
   ```

2. **Проверьте конфигурацию службы:**
   ```bash
   sudo systemctl cat orderbot.service
   ```

3. **Попробуйте запустить от другого пользователя:**
   - Создайте обычного пользователя (не root)
   - Скопируйте проект в его домашнюю директорию
   - Настройте службу для этого пользователя
