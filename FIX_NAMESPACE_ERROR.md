# Исправление ошибки status=226/NAMESPACE

## Проблема

Ошибка `status=226/NAMESPACE` возникает из-за конфликта строгих ограничений безопасности systemd с запуском бота.

## Быстрое исправление

### Вариант 1: Использовать скрипт fix_service.sh (рекомендуется)

```bash
cd ~/projects/telegramordersite
chmod +x fix_service.sh
./fix_service.sh
```

Скрипт автоматически:
- Исправит имя пользователя
- Уберет проблемные ограничения безопасности
- Перезапустит службу

---

### Вариант 2: Исправить вручную

```bash
# 1. Остановите службу
sudo systemctl stop orderbot.service

# 2. Откройте файл службы для редактирования
sudo nano /etc/systemd/system/orderbot.service

# 3. Найдите и ЗАКОММЕНТИРУЙТЕ (добавьте # в начале) эти строки:
#    NoNewPrivileges=true
#    PrivateTmp=true
#    ProtectSystem=strict
#    ProtectHome=read-only
#    ReadWritePaths=...

# 4. Убедитесь, что User и Group указаны правильно (не YOUR_USERNAME!)
#    Если вы root, должно быть:
#    User=root
#    Group=root
#    WorkingDirectory=/home/root/projects/telegramordersite
#    ExecStart=/home/root/projects/telegramordersite/venv/bin/python3 main.py

# 5. Сохраните: Ctrl+O, Enter, Ctrl+X

# 6. Перезагрузите systemd
sudo systemctl daemon-reload

# 7. Запустите службу
sudo systemctl start orderbot.service

# 8. Проверьте статус
sudo systemctl status orderbot.service
```

---

## Пример правильного файла службы

Для пользователя `root`:

```ini
[Unit]
Description=Telegram Order Bot
After=network.target
Documentation=https://github.com/RubeRoid-creat/telegramordersite

[Service]
Type=simple
User=root
Group=root
WorkingDirectory=/home/root/projects/telegramordersite
Environment="PATH=/home/root/projects/telegramordersite/venv/bin"
ExecStart=/home/root/projects/telegramordersite/venv/bin/python3 main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Для обычного пользователя (например, `ubuntu`):

```ini
[Unit]
Description=Telegram Order Bot
After=network.target
Documentation=https://github.com/RubeRoid-creat/telegramordersite

[Service]
Type=simple
User=ubuntu
Group=ubuntu
WorkingDirectory=/home/ubuntu/projects/telegramordersite
Environment="PATH=/home/ubuntu/projects/telegramordersite/venv/bin"
ExecStart=/home/ubuntu/projects/telegramordersite/venv/bin/python3 main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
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
```

---

## Если проблема осталась

1. **Проверьте логи:**
   ```bash
   sudo journalctl -u orderbot.service -n 100
   ```

2. **Проверьте права доступа:**
   ```bash
   ls -la /home/root/projects/telegramordersite
   ls -la /home/root/projects/telegramordersite/venv/bin/python3
   ```

3. **Попробуйте запустить вручную:**
   ```bash
   cd /home/root/projects/telegramordersite
   source venv/bin/activate
   python3 main.py
   ```

4. **Проверьте файл .env:**
   ```bash
   cat /home/root/projects/telegramordersite/.env
   ```

---

## Примечание о безопасности

Ограничения безопасности были убраны для совместимости. Если вам нужна дополнительная безопасность:

1. **Создайте отдельного пользователя** (не root):
   ```bash
   sudo useradd -m -s /bin/bash botuser
   sudo chown -R botuser:botuser /home/botuser/projects/telegramordersite
   ```

2. **Запускайте бота от этого пользователя** в файле службы:
   ```ini
   User=botuser
   Group=botuser
   ```

3. **Включите ограничения безопасности обратно** (если нужно)
