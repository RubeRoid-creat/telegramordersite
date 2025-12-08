#!/bin/bash
# Скрипт обновления Telegram Order Bot

set -e

echo "==================================="
echo "Обновление Telegram Order Bot"
echo "==================================="
echo ""

# Цвета
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

CURRENT_USER=$(whoami)
PROJECT_DIR="/home/$CURRENT_USER/projects/telegramordersite"

# Проверяем, существует ли проект
if [ ! -d "$PROJECT_DIR" ]; then
    echo -e "${RED}Ошибка: Проект не найден в $PROJECT_DIR${NC}"
    echo "Сначала установите бота: ./install.sh"
    exit 1
fi

cd "$PROJECT_DIR"

echo "Создание резервной копии базы данных..."
BACKUP_DIR="/home/$CURRENT_USER/bot_backups"
mkdir -p "$BACKUP_DIR"
DATE=$(date +%Y%m%d_%H%M%S)
if [ -f "orders.db" ]; then
    cp "orders.db" "$BACKUP_DIR/orders_before_update_${DATE}.db"
    echo -e "${GREEN}✓ Резервная копия создана: orders_before_update_${DATE}.db${NC}"
fi
echo ""

echo "Остановка бота..."
sudo systemctl stop orderbot.service
echo -e "${GREEN}✓ Бот остановлен${NC}"
echo ""

echo "Получение обновлений из GitHub..."
git fetch origin
git pull origin main
echo -e "${GREEN}✓ Обновления получены${NC}"
echo ""

echo "Обновление зависимостей..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
echo -e "${GREEN}✓ Зависимости обновлены${NC}"
echo ""

echo "Запуск бота..."
sudo systemctl start orderbot.service
sleep 2
echo -e "${GREEN}✓ Бот запущен${NC}"
echo ""

echo "Проверка статуса..."
sudo systemctl status orderbot.service --no-pager
echo ""

echo "==================================="
echo -e "${GREEN}Обновление завершено!${NC}"
echo "==================================="
echo ""
echo "Для просмотра логов: sudo journalctl -u orderbot.service -f"
echo ""

