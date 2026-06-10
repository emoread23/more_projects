#!/bin/bash

# Скрипт проверки работоспособности сайта
# Использование: bash check.sh

echo "🔍 Проверка работоспособности сайта..."
echo ""

# Цвета для вывода
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Функция проверки
check() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✅ $2${NC}"
    else
        echo -e "${RED}❌ $2${NC}"
    fi
}

# 1. Проверка Nginx
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "1️⃣  Проверка Nginx"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
systemctl is-active --quiet nginx
check $? "Nginx запущен"

nginx -t &>/dev/null
check $? "Конфигурация Nginx корректна"

# 2. Проверка PHP
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "2️⃣  Проверка PHP"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
PHP_VERSION=$(php -r 'echo PHP_MAJOR_VERSION.".".PHP_MINOR_VERSION;' 2>/dev/null)
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ PHP установлен (версия $PHP_VERSION)${NC}"
    systemctl is-active --quiet php${PHP_VERSION}-fpm
    check $? "PHP-FPM запущен"
else
    echo -e "${RED}❌ PHP не установлен${NC}"
fi

# 3. Проверка файлов
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "3️⃣  Проверка файлов сайта"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
[ -f "/var/www/html/index.html" ]
check $? "index.html существует"

[ -f "/var/www/html/send.php" ]
check $? "send.php существует"

[ -f "/var/www/html/ip_submissions.json" ]
check $? "ip_submissions.json существует"

# 4. Проверка прав доступа
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "4️⃣  Проверка прав доступа"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
OWNER=$(stat -c '%U' /var/www/html/index.html 2>/dev/null)
if [ "$OWNER" = "www-data" ]; then
    echo -e "${GREEN}✅ Владелец файлов: www-data${NC}"
else
    echo -e "${YELLOW}⚠️  Владелец файлов: $OWNER (должен быть www-data)${NC}"
fi

if [ -w "/var/www/html/ip_submissions.json" ]; then
    echo -e "${GREEN}✅ ip_submissions.json доступен для записи${NC}"
else
    echo -e "${RED}❌ ip_submissions.json НЕ доступен для записи${NC}"
fi

# 5. Проверка портов
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "5️⃣  Проверка портов"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
netstat -tuln | grep -q ':80 '
check $? "Порт 80 (HTTP) открыт"

netstat -tuln | grep -q ':443 '
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Порт 443 (HTTPS) открыт${NC}"
else
    echo -e "${YELLOW}⚠️  Порт 443 (HTTPS) закрыт (SSL не настроен)${NC}"
fi

# 6. Проверка Telegram токенов
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "6️⃣  Проверка Telegram токенов"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
if [ -f "/var/www/html/send.php" ]; then
    BOT_TOKEN=$(grep -oP "botToken = getenv\('TELEGRAM_BOT_TOKEN'\) \?: '\K[^']*" /var/www/html/send.php 2>/dev/null)
    CHAT_ID=$(grep -oP "chatId = getenv\('TELEGRAM_CHAT_ID'\) \?: '\K[^']*" /var/www/html/send.php 2>/dev/null)
    
    if [ ! -z "$BOT_TOKEN" ] && [ "$BOT_TOKEN" != "8205831359:AAHBk-BCmUMoLvmimaOJl1OReY3OfmBQ7dU" ]; then
        echo -e "${GREEN}✅ Bot Token настроен${NC}"
    else
        echo -e "${YELLOW}⚠️  Bot Token не изменен (используется дефолтный)${NC}"
    fi
    
    if [ ! -z "$CHAT_ID" ] && [ "$CHAT_ID" != "-5121448835" ]; then
        echo -e "${GREEN}✅ Chat ID настроен${NC}"
    else
        echo -e "${YELLOW}⚠️  Chat ID не изменен (используется дефолтный)${NC}"
    fi
fi

# 7. Проверка доступности сайта
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "7️⃣  Проверка доступности сайта"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost 2>/dev/null)
if [ "$HTTP_CODE" = "200" ]; then
    echo -e "${GREEN}✅ Сайт доступен (HTTP 200)${NC}"
else
    echo -e "${RED}❌ Сайт недоступен (HTTP $HTTP_CODE)${NC}"
fi

# 8. Последние ошибки в логах
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "8️⃣  Последние ошибки в логах"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
if [ -f "/var/log/nginx/site_error.log" ]; then
    ERROR_COUNT=$(wc -l < /var/log/nginx/site_error.log)
    if [ $ERROR_COUNT -eq 0 ]; then
        echo -e "${GREEN}✅ Нет ошибок в логах Nginx${NC}"
    else
        echo -e "${YELLOW}⚠️  Найдено ошибок в логах: $ERROR_COUNT${NC}"
        echo "Последние 3 ошибки:"
        tail -n 3 /var/log/nginx/site_error.log
    fi
else
    echo -e "${YELLOW}⚠️  Лог-файл не найден${NC}"
fi

# Итоговая информация
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 ИТОГОВАЯ ИНФОРМАЦИЯ"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "IP адрес сервера: $(hostname -I | awk '{print $1}')"
echo "Путь к сайту: /var/www/html/"
echo ""
echo "📋 Полезные команды:"
echo "  Логи Nginx:  tail -f /var/log/nginx/site_error.log"
echo "  Логи PHP:    tail -f /var/log/php${PHP_VERSION}-fpm.log"
echo "  Перезапуск:  systemctl restart nginx"
echo ""
echo "🧪 Тест отправки формы:"
echo "  curl -X POST http://localhost/send.php \\"
echo "    -H 'Content-Type: application/json' \\"
echo "    -d '{\"Имя\":\"Тест\",\"Телефон\":\"+79991234567\"}'"
echo ""
