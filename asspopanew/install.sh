#!/bin/bash

# Скрипт автоматической установки сайта на VPS
# Использование: sudo bash install.sh

set -e

echo "🚀 Начинаем установку сайта на VPS..."
echo ""

# Проверка прав root
if [ "$EUID" -ne 0 ]; then 
    echo "❌ Запустите скрипт с правами root: sudo bash install.sh"
    exit 1
fi

# Запрос данных
echo "📝 Введите данные для настройки:"
read -p "Домен или IP адрес (например: example.com или 192.168.1.1): " DOMAIN
read -p "Telegram Bot Token: " BOT_TOKEN
read -p "Telegram Chat ID: " CHAT_ID

echo ""
echo "⚙️  Обновляем систему..."
apt update && apt upgrade -y

echo ""
echo "📦 Устанавливаем Nginx и PHP..."
apt install -y nginx php-fpm php-curl php-json

# Определяем версию PHP
PHP_VERSION=$(php -r 'echo PHP_MAJOR_VERSION.".".PHP_MINOR_VERSION;')
echo "✅ Установлен PHP версии: $PHP_VERSION"

echo ""
echo "📁 Настраиваем права доступа..."
cd /var/www/html/
chmod 755 -R .
chmod 644 index.html privacy.html 2>/dev/null || true
chmod 755 send.php 2>/dev/null || true
touch ip_submissions.json
chmod 666 ip_submissions.json
chown -R www-data:www-data /var/www/html/

echo ""
echo "🔐 Настраиваем токены Telegram..."
# Обновляем токены в send.php
if [ -f "send.php" ]; then
    sed -i "s/8205831359:AAHBk-BCmUMoLvmimaOJl1OReY3OfmBQ7dU/$BOT_TOKEN/g" send.php
    sed -i "s/-5121448835/$CHAT_ID/g" send.php
    echo "✅ Токены обновлены в send.php"
fi

# Обновляем токены в send.py
if [ -f "send.py" ]; then
    sed -i "s/8205831359:AAHBk-BCmUMoLvmimaOJl1OReY3OfmBQ7dU/$BOT_TOKEN/g" send.py
    sed -i "s/-5121448835/$CHAT_ID/g" send.py
    echo "✅ Токены обновлены в send.py"
fi

echo ""
echo "🌐 Настраиваем Nginx..."
cat > /etc/nginx/sites-available/mysite << EOF
server {
    listen 80;
    server_name $DOMAIN;
    
    root /var/www/html;
    index index.html;
    
    # Логи
    access_log /var/log/nginx/site_access.log;
    error_log /var/log/nginx/site_error.log;
    
    # Основная страница
    location / {
        try_files \$uri \$uri/ =404;
    }
    
    # Обработка PHP
    location ~ \.php$ {
        include snippets/fastcgi-php.conf;
        fastcgi_pass unix:/var/run/php/php${PHP_VERSION}-fpm.sock;
        fastcgi_param SCRIPT_FILENAME \$document_root\$fastcgi_script_name;
        include fastcgi_params;
    }
    
    # Запрет доступа к служебным файлам
    location ~ /\. {
        deny all;
    }
    
    location ~* \.(json|md|sh)$ {
        deny all;
    }
}
EOF

# Активируем сайт
ln -sf /etc/nginx/sites-available/mysite /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

# Проверяем конфигурацию
if nginx -t; then
    echo "✅ Конфигурация Nginx корректна"
    systemctl restart nginx
    echo "✅ Nginx перезапущен"
else
    echo "❌ Ошибка в конфигурации Nginx"
    exit 1
fi

echo ""
echo "🔥 Настраиваем Firewall..."
if command -v ufw &> /dev/null; then
    ufw --force enable
    ufw allow 'Nginx Full'
    ufw allow OpenSSH
    echo "✅ Firewall настроен"
else
    echo "⚠️  UFW не установлен, пропускаем настройку firewall"
fi

echo ""
echo "✅ Установка завершена!"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎉 Ваш сайт доступен по адресу:"
echo "   http://$DOMAIN"
echo ""
echo "📋 Полезные команды:"
echo "   Логи Nginx:  tail -f /var/log/nginx/site_error.log"
echo "   Логи PHP:    tail -f /var/log/php${PHP_VERSION}-fpm.log"
echo "   Перезапуск:  systemctl restart nginx"
echo ""
echo "🔒 Для установки SSL сертификата выполните:"
echo "   apt install -y certbot python3-certbot-nginx"
echo "   certbot --nginx -d $DOMAIN"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
