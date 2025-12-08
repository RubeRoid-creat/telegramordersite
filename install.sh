#!/bin/bash
# Скрипт автоматической установки Telegram Order Bot

set -e

echo "==================================="
echo "Установка Telegram Order Bot"
echo "==================================="
echo ""

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Проверка, запущен ли скрипт от root
if [ "$EUID" -eq 0 ]; then 
    echo -e "${RED}Не запускайте этот скрипт от root!${NC}"
    echo "Используйте: ./install.sh"
    exit 1
fi

# Получаем имя текущего пользователя
CURRENT_USER=$(whoami)
HOME_DIR="/home/$CURRENT_USER"
PROJECT_DIR="$HOME_DIR/projects/telegramordersite"

echo -e "${YELLOW}Пользователь:${NC} $CURRENT_USER"
echo -e "${YELLOW}Домашняя директория:${NC} $HOME_DIR"
echo ""

# Проверка Python 3.9+
echo "Проверка версии Python..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
REQUIRED_VERSION="3.9"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then 
    echo -e "${RED}Ошибка: Требуется Python $REQUIRED_VERSION или выше${NC}"
    echo "Установите Python 3.9+:"
    echo "sudo apt update && sudo apt install -y python3.9 python3.9-venv python3-pip"
    exit 1
fi

echo -e "${GREEN}✓ Python $PYTHON_VERSION установлен${NC}"
echo ""

# Создаём директорию для проектов, если её нет
if [ ! -d "$HOME_DIR/projects" ]; then
    echo "Создаём директорию для проектов..."
    mkdir -p "$HOME_DIR/projects"
fi

# Проверяем, клонирован ли уже репозиторий
if [ -d "$PROJECT_DIR" ]; then
    echo -e "${YELLOW}Репозиторий уже существует в $PROJECT_DIR${NC}"
    read -p "Хотите переустановить? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "Удаляем старую версию..."
        rm -rf "$PROJECT_DIR"
    else
        echo "Установка отменена."
        exit 0
    fi
fi

# Клонируем репозиторий
echo "Клонирование репозитория..."
git clone https://github.com/RubeRoid-creat/telegramordersite.git "$PROJECT_DIR"
cd "$PROJECT_DIR"
echo -e "${GREEN}✓ Репозиторий клонирован${NC}"
echo ""

# Создаём виртуальное окружение
echo "Создание виртуального окружения..."
python3 -m venv venv
source venv/bin/activate
echo -e "${GREEN}✓ Виртуальное окружение создано${NC}"
echo ""

# Устанавливаем зависимости
echo "Установка зависимостей..."
pip install --upgrade pip
pip install -r requirements.txt
echo -e "${GREEN}✓ Зависимости установлены${NC}"
echo ""

# Создаём .env файл
if [ ! -f ".env" ]; then
    echo "Настройка переменных окружения..."
    cp env.example .env
    
    echo ""
    echo -e "${YELLOW}Введите данные для подключения:${NC}"
    read -p "Токен бота (от @BotFather): " BOT_TOKEN
    read -p "ID основной группы: " MAIN_GROUP_ID
    
    # Записываем в .env
    sed -i "s/BOT_TOKEN=.*/BOT_TOKEN=$BOT_TOKEN/" .env
    sed -i "s/MAIN_GROUP_ID=.*/MAIN_GROUP_ID=$MAIN_GROUP_ID/" .env
    
    echo -e "${GREEN}✓ Файл .env настроен${NC}"
else
    echo -e "${YELLOW}Файл .env уже существует, пропускаем${NC}"
fi
echo ""

# Создаём systemd service
echo "Настройка автозапуска..."
SERVICE_FILE="/tmp/orderbot.service"

cat > "$SERVICE_FILE" << EOF
[Unit]
Description=Telegram Order Bot
After=network.target

[Service]
Type=simple
User=$CURRENT_USER
WorkingDirectory=$PROJECT_DIR
Environment="PATH=$PROJECT_DIR/venv/bin"
ExecStart=$PROJECT_DIR/venv/bin/python3 main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo mv "$SERVICE_FILE" /etc/systemd/system/orderbot.service
sudo systemctl daemon-reload
echo -e "${GREEN}✓ Systemd service создан${NC}"
echo ""

# Создаём скрипт резервного копирования
echo "Создание скрипта резервного копирования..."
BACKUP_SCRIPT="$HOME_DIR/backup_bot.sh"

cat > "$BACKUP_SCRIPT" << 'EOF'
#!/bin/bash
BACKUP_DIR="/home/$(whoami)/bot_backups"
PROJECT_DIR="/home/$(whoami)/projects/telegramordersite"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p "$BACKUP_DIR"
cp "$PROJECT_DIR/orders.db" "$BACKUP_DIR/orders_${DATE}.db"
find "$BACKUP_DIR" -name "orders_*.db" -mtime +7 -delete

echo "Backup created: orders_${DATE}.db"
EOF

chmod +x "$BACKUP_SCRIPT"
echo -e "${GREEN}✓ Скрипт резервного копирования создан${NC}"
echo ""

# Спрашиваем, добавить ли в cron
read -p "Добавить автоматическое резервное копирование (каждый день в 3:00)? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    (crontab -l 2>/dev/null; echo "0 3 * * * $BACKUP_SCRIPT >> $HOME_DIR/backup.log 2>&1") | crontab -
    echo -e "${GREEN}✓ Резервное копирование добавлено в cron${NC}"
fi
echo ""

# Спрашиваем, запустить ли бота сейчас
read -p "Запустить бота сейчас? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    sudo systemctl enable orderbot.service
    sudo systemctl start orderbot.service
    sleep 2
    sudo systemctl status orderbot.service
    echo ""
    echo -e "${GREEN}✓ Бот запущен!${NC}"
else
    echo "Для запуска бота выполните:"
    echo "  sudo systemctl enable orderbot.service"
    echo "  sudo systemctl start orderbot.service"
fi

echo ""
echo "==================================="
echo -e "${GREEN}Установка завершена!${NC}"
echo "==================================="
echo ""
echo "Полезные команды:"
echo "  Статус бота:     sudo systemctl status orderbot.service"
echo "  Логи:            sudo journalctl -u orderbot.service -f"
echo "  Перезапуск:      sudo systemctl restart orderbot.service"
echo "  Резервная копия: $BACKUP_SCRIPT"
echo ""
echo "Документация: $PROJECT_DIR/DEPLOY.md"
echo ""

