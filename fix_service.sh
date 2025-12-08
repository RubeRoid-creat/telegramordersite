#!/bin/bash
# Скрипт исправления имени пользователя в systemd service

set -e

echo "============================================"
echo "Исправление orderbot.service"
echo "============================================"
echo ""

# Цвета
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Определяем текущего пользователя
CURRENT_USER=$(whoami)

# Определяем директорию проекта
# Проверяем, где находится проект
if [ -d "/root/telegramordersite" ]; then
    PROJECT_DIR="/root/telegramordersite"
elif [ -d "/root/projects/telegramordersite" ]; then
    PROJECT_DIR="/root/projects/telegramordersite"
elif [ "$CURRENT_USER" = "root" ]; then
    # Если root, но проект не найден, используем стандартный путь
    PROJECT_DIR="/root/projects/telegramordersite"
else
    PROJECT_DIR="/home/$CURRENT_USER/projects/telegramordersite"
fi

echo -e "${YELLOW}Текущий пользователь:${NC} $CURRENT_USER"
echo -e "${YELLOW}Директория проекта:${NC} $PROJECT_DIR"
echo ""

# Проверяем, существует ли проект
if [ ! -d "$PROJECT_DIR" ]; then
    echo -e "${RED}Ошибка: Проект не найден в $PROJECT_DIR${NC}"
    echo "Проверьте путь к проекту!"
    exit 1
fi

# Проверяем виртуальное окружение
if [ ! -d "$PROJECT_DIR/venv" ]; then
    echo -e "${YELLOW}Виртуальное окружение не найдено. Создаём...${NC}"
    cd "$PROJECT_DIR"
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
    echo -e "${GREEN}✓ Виртуальное окружение создано${NC}"
else
    echo -e "${GREEN}✓ Виртуальное окружение найдено${NC}"
fi

# Проверяем наличие Python в venv
PYTHON_PATH="$PROJECT_DIR/venv/bin/python3"
if [ ! -f "$PYTHON_PATH" ]; then
    echo -e "${RED}Ошибка: Python не найден в $PYTHON_PATH${NC}"
    echo "Пересоздаём виртуальное окружение..."
    cd "$PROJECT_DIR"
    rm -rf venv
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
    echo -e "${GREEN}✓ Виртуальное окружение пересоздано${NC}"
else
    echo -e "${GREEN}✓ Python найден: $PYTHON_PATH${NC}"
    # Проверяем права на выполнение
    if [ ! -x "$PYTHON_PATH" ]; then
        echo -e "${YELLOW}Исправляем права на выполнение...${NC}"
        chmod +x "$PYTHON_PATH"
    fi
fi

# Проверяем main.py
if [ ! -f "$PROJECT_DIR/main.py" ]; then
    echo -e "${RED}Ошибка: main.py не найден в $PROJECT_DIR${NC}"
    exit 1
fi

echo ""

# Проверяем, существует ли файл службы
if [ ! -f "/etc/systemd/system/orderbot.service" ]; then
    echo -e "${RED}Ошибка: Файл службы /etc/systemd/system/orderbot.service не найден${NC}"
    echo "Сначала запустите: ./setup_systemd.sh"
    exit 1
fi

echo "Создание правильного файла службы..."
SERVICE_FILE="/tmp/orderbot.service"

cat > "$SERVICE_FILE" << EOF
[Unit]
Description=Telegram Order Bot
After=network.target
Documentation=https://github.com/RubeRoid-creat/telegramordersite

[Service]
Type=simple
User=$CURRENT_USER
Group=$CURRENT_USER
WorkingDirectory=$PROJECT_DIR
Environment="PATH=$PROJECT_DIR/venv/bin"
ExecStart=$PROJECT_DIR/venv/bin/python3 main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

# Ограничения безопасности (ослаблены для совместимости)
# NoNewPrivileges=true
# PrivateTmp=true
# ProtectSystem=strict
# ProtectHome=read-only
# ReadWritePaths=$PROJECT_DIR

[Install]
WantedBy=multi-user.target
EOF

echo -e "${GREEN}✓ Файл службы создан${NC}"
echo ""

echo "Остановка текущей службы..."
sudo systemctl stop orderbot.service 2>/dev/null || true
echo -e "${GREEN}✓ Служба остановлена${NC}"
echo ""

echo "Установка исправленного файла службы..."
sudo mv "$SERVICE_FILE" /etc/systemd/system/orderbot.service
echo -e "${GREEN}✓ Файл службы установлен${NC}"
echo ""

echo "Перезагрузка systemd..."
sudo systemctl daemon-reload
echo -e "${GREEN}✓ Systemd перезагружен${NC}"
echo ""

echo "Запуск службы..."
sudo systemctl start orderbot.service
sleep 2
echo -e "${GREEN}✓ Служба запущена${NC}"
echo ""

echo "Проверка статуса..."
if systemctl is-active --quiet orderbot.service; then
    echo -e "${GREEN}✓✓✓ Служба работает успешно!${NC}"
    echo ""
    sudo systemctl status orderbot.service --no-pager
else
    echo -e "${RED}✗ Ошибка: Служба не запустилась${NC}"
    echo ""
    echo "Последние логи:"
    sudo journalctl -u orderbot.service -n 30 --no-pager
    echo ""
    echo "Проверьте:"
    echo "1. Существует ли виртуальное окружение: ls -la $PROJECT_DIR/venv"
    echo "2. Существует ли main.py: ls -la $PROJECT_DIR/main.py"
    echo "3. Есть ли файл .env: ls -la $PROJECT_DIR/.env"
    exit 1
fi

echo ""
echo "============================================"
echo -e "${GREEN}Исправление завершено успешно!${NC}"
echo "============================================"
echo ""
echo "Полезные команды:"
echo "  Статус:      sudo systemctl status orderbot.service"
echo "  Логи:        sudo journalctl -u orderbot.service -f"
echo "  Перезапуск:  sudo systemctl restart orderbot.service"
echo ""
