#!/bin/bash
# Быстрая настройка systemd service для бота

set -e

echo "============================================"
echo "Настройка автозапуска Telegram Order Bot"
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

# Проверяем, существует ли проект
if [ ! -d "$PROJECT_DIR" ]; then
    echo -e "${RED}Ошибка: Проект не найден в $PROJECT_DIR${NC}"
    echo "Сначала клонируйте репозиторий:"
    echo "  git clone https://github.com/RubeRoid-creat/telegramordersite.git ~/projects/telegramordersite"
    exit 1
fi

# Проверяем, существует ли виртуальное окружение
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
    echo -e "${YELLOW}Python не найден в venv. Пересоздаём виртуальное окружение...${NC}"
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

# Проверяем, существует ли .env
if [ ! -f "$PROJECT_DIR/.env" ]; then
    echo -e "${YELLOW}Предупреждение: Файл .env не найден${NC}"
    echo "Не забудьте создать .env файл с BOT_TOKEN и MAIN_GROUP_ID"
    echo ""
fi

echo -e "${YELLOW}Пользователь:${NC} $CURRENT_USER"
echo -e "${YELLOW}Директория проекта:${NC} $PROJECT_DIR"
echo ""

# Создаём временный файл службы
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

echo "Создание systemd service..."
sudo mv "$SERVICE_FILE" /etc/systemd/system/orderbot.service
echo -e "${GREEN}✓ Файл службы создан${NC}"
echo ""

echo "Перезагрузка systemd..."
sudo systemctl daemon-reload
echo -e "${GREEN}✓ Systemd перезагружен${NC}"
echo ""

echo "Включение автозапуска..."
sudo systemctl enable orderbot.service
echo -e "${GREEN}✓ Автозапуск включен${NC}"
echo ""

# Спрашиваем, запустить ли службу сейчас
read -p "Запустить службу сейчас? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Запуск службы..."
    sudo systemctl start orderbot.service
    sleep 2
    echo ""
    echo "Статус службы:"
    sudo systemctl status orderbot.service --no-pager
    echo ""
    if systemctl is-active --quiet orderbot.service; then
        echo -e "${GREEN}✓ Служба успешно запущена!${NC}"
    else
        echo -e "${RED}✗ Ошибка запуска службы${NC}"
        echo "Проверьте логи: sudo journalctl -u orderbot.service -n 50"
    fi
else
    echo "Для запуска службы выполните:"
    echo "  sudo systemctl start orderbot.service"
fi

echo ""
echo "============================================"
echo -e "${GREEN}Настройка завершена!${NC}"
echo "============================================"
echo ""
echo "Полезные команды:"
echo "  Статус:      sudo systemctl status orderbot.service"
echo "  Логи:        sudo journalctl -u orderbot.service -f"
echo "  Перезапуск:  sudo systemctl restart orderbot.service"
echo "  Остановка:   sudo systemctl stop orderbot.service"
echo ""
echo "Документация: $PROJECT_DIR/SYSTEMD.md"
echo ""
