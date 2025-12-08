# Настройка автозапуска бота как службы systemd

## Вариант 1: Автоматическая установка

Используйте скрипт установки, который автоматически настроит службу:

```bash
chmod +x install.sh
./install.sh
```

Скрипт установит все зависимости и настроит автозапуск.

---

## Вариант 2: Ручная настройка

### 1. Скопируйте файл службы

```bash
# Замените YOUR_USERNAME на ваше имя пользователя
USERNAME=$(whoami)

# Скопируйте файл и замените username
sudo cp orderbot.service /etc/systemd/system/orderbot.service
sudo sed -i "s/YOUR_USERNAME/$USERNAME/g" /etc/systemd/system/orderbot.service
```

### 2. Или создайте файл службы вручную

```bash
sudo nano /etc/systemd/system/orderbot.service
```

Вставьте содержимое (замените `YOUR_USERNAME` на ваше имя пользователя):

```ini
[Unit]
Description=Telegram Order Bot
After=network.target
Documentation=https://github.com/RubeRoid-creat/telegramordersite

[Service]
Type=simple
User=YOUR_USERNAME
Group=YOUR_USERNAME
WorkingDirectory=/home/YOUR_USERNAME/projects/telegramordersite
Environment="PATH=/home/YOUR_USERNAME/projects/telegramordersite/venv/bin"
ExecStart=/home/YOUR_USERNAME/projects/telegramordersite/venv/bin/python3 main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

# Ограничения безопасности
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths=/home/YOUR_USERNAME/projects/telegramordersite

[Install]
WantedBy=multi-user.target
```

Сохраните файл: `Ctrl+O`, затем `Enter`, затем `Ctrl+X`

### 3. Перезагрузите systemd

```bash
sudo systemctl daemon-reload
```

### 4. Включите автозапуск

```bash
# Включить автозапуск при загрузке системы
sudo systemctl enable orderbot.service
```

### 5. Запустите службу

```bash
sudo systemctl start orderbot.service
```

### 6. Проверьте статус

```bash
sudo systemctl status orderbot.service
```

Вывод должен содержать `Active: active (running)`:

```
● orderbot.service - Telegram Order Bot
     Loaded: loaded (/etc/systemd/system/orderbot.service; enabled; vendor preset: enabled)
     Active: active (running) since ...
```

---

## Управление службой

### Основные команды

```bash
# Запустить бота
sudo systemctl start orderbot.service

# Остановить бота
sudo systemctl stop orderbot.service

# Перезапустить бота
sudo systemctl restart orderbot.service

# Проверить статус
sudo systemctl status orderbot.service

# Включить автозапуск
sudo systemctl enable orderbot.service

# Отключить автозапуск
sudo systemctl disable orderbot.service

# Перезагрузить конфигурацию после изменения файла службы
sudo systemctl daemon-reload
```

### Просмотр логов

```bash
# Последние 50 строк
sudo journalctl -u orderbot.service -n 50

# Просмотр в реальном времени
sudo journalctl -u orderbot.service -f

# Логи за сегодня
sudo journalctl -u orderbot.service --since today

# Логи за последний час
sudo journalctl -u orderbot.service --since "1 hour ago"

# Логи с фильтром по приоритету (только ошибки)
sudo journalctl -u orderbot.service -p err

# Экспорт логов в файл
sudo journalctl -u orderbot.service > bot_logs.txt
```

---

## Проверка автозапуска

### Тест 1: Перезапуск службы

```bash
sudo systemctl restart orderbot.service
sleep 3
sudo systemctl status orderbot.service
```

Служба должна быть в статусе `active (running)`.

### Тест 2: Проверка после перезагрузки

```bash
# Перезагрузите сервер
sudo reboot

# После перезагрузки проверьте статус
sudo systemctl status orderbot.service
```

Служба должна автоматически запуститься.

### Тест 3: Проверка автоматического перезапуска

```bash
# Найдите PID процесса бота
sudo systemctl status orderbot.service | grep "Main PID"

# Принудительно завершите процесс (замените PID на реальный)
sudo kill -9 <PID>

# Подождите 10 секунд и проверьте статус
sleep 10
sudo systemctl status orderbot.service
```

Служба должна автоматически перезапуститься через 10 секунд (RestartSec=10).

---

## Устранение проблем

### Служба не запускается

1. Проверьте логи:
```bash
sudo journalctl -u orderbot.service -n 100
```

2. Проверьте права доступа:
```bash
ls -la /home/$(whoami)/projects/telegramordersite
ls -la /home/$(whoami)/projects/telegramordersite/venv
```

3. Проверьте конфигурацию:
```bash
sudo systemctl cat orderbot.service
```

4. Проверьте, что файлы существуют:
```bash
ls -la /home/$(whoami)/projects/telegramordersite/main.py
ls -la /home/$(whoami)/projects/telegramordersite/venv/bin/python3
```

### Служба не автоматически запускается после перезагрузки

1. Проверьте, включен ли автозапуск:
```bash
sudo systemctl is-enabled orderbot.service
```

Должно быть `enabled`. Если `disabled`, выполните:
```bash
sudo systemctl enable orderbot.service
```

2. Проверьте зависимости:
```bash
systemctl list-dependencies orderbot.service
```

### Служба постоянно перезапускается

1. Проверьте логи на наличие ошибок:
```bash
sudo journalctl -u orderbot.service -f
```

2. Проверьте переменные окружения:
```bash
cat /home/$(whoami)/projects/telegramordersite/.env
```

3. Попробуйте запустить бота вручную:
```bash
cd /home/$(whoami)/projects/telegramordersite
source venv/bin/activate
python3 main.py
```

---

## Изменение конфигурации службы

Если нужно изменить параметры службы:

1. Отредактируйте файл:
```bash
sudo nano /etc/systemd/system/orderbot.service
```

2. Перезагрузите конфигурацию:
```bash
sudo systemctl daemon-reload
```

3. Перезапустите службу:
```bash
sudo systemctl restart orderbot.service
```

---

## Удаление службы

Если нужно удалить автозапуск:

```bash
# Остановите службу
sudo systemctl stop orderbot.service

# Отключите автозапуск
sudo systemctl disable orderbot.service

# Удалите файл службы
sudo rm /etc/systemd/system/orderbot.service

# Перезагрузите systemd
sudo systemctl daemon-reload
```

---

## Мониторинг службы

### Создание скрипта мониторинга

```bash
nano ~/monitor_bot.sh
```

Содержимое:

```bash
#!/bin/bash

# Проверка статуса бота
if systemctl is-active --quiet orderbot.service; then
    echo "✓ Бот работает"
    echo "Время работы: $(systemctl show orderbot.service -p ActiveEnterTimestamp --value)"
    echo "PID: $(systemctl show orderbot.service -p MainPID --value)"
    
    # Использование памяти
    PID=$(systemctl show orderbot.service -p MainPID --value)
    if [ "$PID" != "0" ]; then
        echo "Память: $(ps -p $PID -o rss= | awk '{print $1/1024 " MB"}')"
    fi
else
    echo "✗ Бот не работает!"
    echo "Последние ошибки:"
    sudo journalctl -u orderbot.service -n 10 -p err
fi
```

Сделайте исполняемым:

```bash
chmod +x ~/monitor_bot.sh
```

Запуск:

```bash
~/monitor_bot.sh
```

### Добавление в cron для периодической проверки

```bash
crontab -e
```

Добавьте:

```
# Проверка каждые 5 минут
*/5 * * * * ~/monitor_bot.sh >> ~/bot_monitor.log 2>&1
```

---

## Полезные ссылки

- [Документация systemd](https://www.freedesktop.org/software/systemd/man/systemd.service.html)
- [Руководство по systemd на русском](https://wiki.archlinux.org/title/Systemd_(Русский))
- [Troubleshooting systemd](https://www.digitalocean.com/community/tutorials/how-to-use-systemctl-to-manage-systemd-services-and-units)

---

## Быстрая справка

```bash
# Основные команды (в одну строку)
sudo systemctl start orderbot.service    # Запуск
sudo systemctl stop orderbot.service     # Остановка
sudo systemctl restart orderbot.service  # Перезапуск
sudo systemctl status orderbot.service   # Статус
sudo systemctl enable orderbot.service   # Включить автозапуск
sudo systemctl disable orderbot.service  # Отключить автозапуск

# Логи (в одну строку)
sudo journalctl -u orderbot.service -f  # Просмотр в реальном времени
sudo journalctl -u orderbot.service -n 50  # Последние 50 строк
```
