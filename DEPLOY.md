# Инструкция по развертыванию бота на сервере

## Требования

- Ubuntu 20.04+ / Debian 11+
- Python 3.9+
- Git
- Права sudo

## 1. Установка на сервер

### Подключитесь к серверу по SSH

```bash
ssh user@your-server-ip
```

### Установите необходимые пакеты

```bash
# Обновляем систему
sudo apt update && sudo apt upgrade -y

# Устанавливаем Python и зависимости
sudo apt install -y python3 python3-pip python3-venv git

# Проверяем версию Python (должна быть 3.9+)
python3 --version
```

### Клонируйте репозиторий

```bash
# Создаём директорию для проектов
mkdir -p ~/projects
cd ~/projects

# Клонируем репозиторий
git clone https://github.com/RubeRoid-creat/telegramordersite.git
cd telegramordersite
```

## 2. Настройка окружения

### Создайте виртуальное окружение

```bash
python3 -m venv venv
source venv/bin/activate
```

### Установите зависимости

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Настройте переменные окружения

```bash
# Скопируйте файл с примером
cp env.example .env

# Отредактируйте файл .env
nano .env
```

Заполните в `.env`:
```
BOT_TOKEN=ваш_токен_бота_от_BotFather
MAIN_GROUP_ID=ID_основной_группы
```

Для получения ID группы:
1. Добавьте бота в группу
2. Отправьте любое сообщение
3. Откройте: `https://api.telegram.org/bot<BOT_TOKEN>/getUpdates`
4. Найдите `"chat":{"id":-1234567890}` - это ID группы

## 3. Запуск вручную (для тестирования)

```bash
# Активируйте виртуальное окружение
source venv/bin/activate

# Запустите бота
python3 main.py
```

Для остановки: `Ctrl+C`

## 4. Автозапуск через systemd

### Создайте systemd service

```bash
sudo nano /etc/systemd/system/orderbot.service
```

Вставьте содержимое (замените `username` на ваше имя пользователя):

```ini
[Unit]
Description=Telegram Order Bot
After=network.target

[Service]
Type=simple
User=username
WorkingDirectory=/home/username/projects/telegramordersite
Environment="PATH=/home/username/projects/telegramordersite/venv/bin"
ExecStart=/home/username/projects/telegramordersite/venv/bin/python3 main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Запустите сервис

```bash
# Перезагрузите systemd
sudo systemctl daemon-reload

# Включите автозапуск
sudo systemctl enable orderbot.service

# Запустите бота
sudo systemctl start orderbot.service

# Проверьте статус
sudo systemctl status orderbot.service
```

## 5. Управление ботом

### Просмотр логов

```bash
# Последние 50 строк
sudo journalctl -u orderbot.service -n 50

# Просмотр в реальном времени
sudo journalctl -u orderbot.service -f
```

### Остановка/запуск/перезапуск

```bash
# Остановить
sudo systemctl stop orderbot.service

# Запустить
sudo systemctl start orderbot.service

# Перезапустить
sudo systemctl restart orderbot.service

# Статус
sudo systemctl status orderbot.service
```

## 6. Обновление бота

```bash
# Перейдите в директорию проекта
cd ~/projects/telegramordersite

# Остановите бота
sudo systemctl stop orderbot.service

# Получите последние изменения
git pull origin main

# Активируйте виртуальное окружение
source venv/bin/activate

# Обновите зависимости (если изменились)
pip install -r requirements.txt

# Запустите бота
sudo systemctl start orderbot.service

# Проверьте статус
sudo systemctl status orderbot.service
```

## 7. Резервное копирование базы данных

```bash
# Создайте скрипт резервного копирования
nano ~/backup_bot.sh
```

Содержимое скрипта:

```bash
#!/bin/bash
BACKUP_DIR="/home/$(whoami)/bot_backups"
PROJECT_DIR="/home/$(whoami)/projects/telegramordersite"
DATE=$(date +%Y%m%d_%H%M%S)

# Создаём директорию для бэкапов
mkdir -p "$BACKUP_DIR"

# Копируем базу данных
cp "$PROJECT_DIR/orders.db" "$BACKUP_DIR/orders_${DATE}.db"

# Удаляем бэкапы старше 7 дней
find "$BACKUP_DIR" -name "orders_*.db" -mtime +7 -delete

echo "Backup created: orders_${DATE}.db"
```

Сделайте скрипт исполняемым:

```bash
chmod +x ~/backup_bot.sh
```

Добавьте в cron для автоматического резервного копирования каждый день в 3:00:

```bash
crontab -e
```

Добавьте строку:

```
0 3 * * * /home/username/backup_bot.sh >> /home/username/backup.log 2>&1
```

## 8. Настройка firewall (опционально)

```bash
# Разрешаем SSH
sudo ufw allow 22/tcp

# Включаем firewall
sudo ufw enable

# Проверяем статус
sudo ufw status
```

## 9. Мониторинг

### Проверка работы бота

```bash
# Проверить, запущен ли процесс
ps aux | grep python3

# Проверить использование памяти
top -p $(pgrep -f "python3 main.py")
```

## 10. Устранение проблем

### Бот не запускается

```bash
# Проверьте логи
sudo journalctl -u orderbot.service -n 100

# Проверьте права доступа
ls -la /home/username/projects/telegramordersite

# Проверьте виртуальное окружение
source venv/bin/activate
python3 -c "import aiogram; print(aiogram.__version__)"
```

### Бот не видит сообщения в группе

1. Проверьте, что бот является админом группы
2. Проверьте Privacy Mode в @BotFather (должен быть выключен)
3. Проверьте MAIN_GROUP_ID в .env

### База данных повреждена

```bash
# Остановите бота
sudo systemctl stop orderbot.service

# Восстановите из бэкапа
cp ~/bot_backups/orders_ДАТА.db ~/projects/telegramordersite/orders.db

# Запустите бота
sudo systemctl start orderbot.service
```

## Поддержка

При возникновении проблем проверьте:
1. Логи: `sudo journalctl -u orderbot.service -n 100`
2. Статус: `sudo systemctl status orderbot.service`
3. Переменные окружения в `.env`
4. Права доступа к файлам

