# 🚀 Установка сайта на VPS (пошаговая инструкция)

## 📋 Что вам понадобится

- VPS с Ubuntu/Debian (или другой Linux)
- SSH доступ к серверу
- Домен (опционально, можно использовать IP)

---

## 🔧 Шаг 1: Подключение к VPS

```bash
ssh root@ваш_ip_адрес
# или
ssh ваш_пользователь@ваш_ip_адрес
```

---

## 📦 Шаг 2: Установка необходимого ПО

### Обновляем систему:
```bash
apt update && apt upgrade -y
```

### Устанавливаем Nginx, PHP и Python:
```bash
apt install -y nginx php-fpm php-curl php-json python3 python3-pip
```

### Проверяем установку:
```bash
nginx -v
php -v
python3 --version
```

---

## 📁 Шаг 3: Загрузка файлов сайта на VPS

### Вариант A: Через SCP (с вашего компьютера)
```bash
# На вашем компьютере (не на VPS!)
scp -r /путь/к/папке/сайта/* root@ваш_ip:/var/www/html/
```

### Вариант B: Через Git (если сайт в репозитории)
```bash
# На VPS
cd /var/www/html/
git clone https://github.com/ваш_репозиторий.git .
```

### Вариант C: Через FileZilla/WinSCP
1. Подключитесь к VPS через SFTP
2. Загрузите все файлы в `/var/www/html/`

---

## ⚙️ Шаг 4: Настройка прав доступа

```bash
cd /var/www/html/
chmod 755 -R .
chmod 644 index.html
chmod 755 send.php send.py server.py
chown -R www-data:www-data /var/www/html/

# Создаем файл для хранения IP (для ограничения заявок)
touch ip_submissions.json
chmod 666 ip_submissions.json
chown www-data:www-data ip_submissions.json
```

---

## 🌐 Шаг 5: Настройка Nginx

### Создаем конфигурацию сайта:
```bash
nano /etc/nginx/sites-available/mysite
```

### Вставляем конфигурацию:

#### Вариант 1: Использование PHP (рекомендуется для простоты)
```nginx
server {
    listen 80;
    server_name ваш_домен.ru;  # или IP адрес
    
    root /var/www/html;
    index index.html;
    
    # Логи
    access_log /var/log/nginx/site_access.log;
    error_log /var/log/nginx/site_error.log;
    
    # Основная страница
    location / {
        try_files $uri $uri/ =404;
    }
    
    # Обработка PHP (для send.php)
    location ~ \.php$ {
        include snippets/fastcgi-php.conf;
        fastcgi_pass unix:/var/run/php/php8.1-fpm.sock;  # Проверьте версию PHP!
        fastcgi_param SCRIPT_FILENAME $document_root$fastcgi_script_name;
        include fastcgi_params;
    }
    
    # Запрет доступа к служебным файлам
    location ~ /\. {
        deny all;
    }
    
    location ~* \.(json|md)$ {
        deny all;
    }
}
```

#### Вариант 2: Использование Python (если нужен Python)
```nginx
server {
    listen 80;
    server_name ваш_домен.ru;
    
    root /var/www/html;
    index index.html;
    
    # Статические файлы
    location / {
        try_files $uri $uri/ =404;
    }
    
    # Проксирование на Python сервер
    location /send.py {
        proxy_pass http://127.0.0.1:9000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

### Проверяем версию PHP:
```bash
ls /var/run/php/
# Увидите что-то вроде: php8.1-fpm.sock или php7.4-fpm.sock
# Замените в конфиге на вашу версию!
```

### Активируем сайт:
```bash
ln -s /etc/nginx/sites-available/mysite /etc/nginx/sites-enabled/
rm /etc/nginx/sites-enabled/default  # Удаляем дефолтный сайт
nginx -t  # Проверяем конфигурацию
systemctl restart nginx
```

---

## 🔐 Шаг 6: Настройка токенов Telegram

### Откройте send.php:
```bash
nano /var/www/html/send.php
```

### Найдите и замените:
```php
$botToken = getenv('TELEGRAM_BOT_TOKEN') ?: 'ВАШ_ТОКЕН_СЮДА';
$chatId = getenv('TELEGRAM_CHAT_ID') ?: 'ВАШ_CHAT_ID_СЮДА';
```

### Или используйте переменные окружения (безопаснее):
```bash
nano /etc/environment
```

Добавьте:
```
TELEGRAM_BOT_TOKEN="ваш_токен_от_botfather"
TELEGRAM_CHAT_ID="ваш_chat_id"
```

Перезагрузите:
```bash
source /etc/environment
systemctl restart php8.1-fpm  # Замените на вашу версию PHP
```

---

## 🐍 Шаг 7: Запуск Python сервера (если используете Python)

### Создаем systemd сервис:
```bash
nano /etc/systemd/system/telegram-bot.service
```

### Вставляем:
```ini
[Unit]
Description=Telegram Form Handler
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/html
Environment="TELEGRAM_BOT_TOKEN=ваш_токен"
Environment="TELEGRAM_CHAT_ID=ваш_chat_id"
ExecStart=/usr/bin/python3 /var/www/html/send.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Запускаем:
```bash
systemctl daemon-reload
systemctl enable telegram-bot
systemctl start telegram-bot
systemctl status telegram-bot  # Проверяем статус
```

---

## 🔥 Шаг 8: Настройка Firewall

```bash
# Разрешаем HTTP и HTTPS
ufw allow 'Nginx Full'
ufw allow OpenSSH
ufw enable
ufw status
```

---

## 🌍 Шаг 9: Настройка домена (опционально)

Если у вас есть домен:

1. Зайдите в панель управления доменом
2. Создайте A-запись:
   - Имя: `@` (или `www`)
   - Тип: `A`
   - Значение: `IP_вашего_VPS`
   - TTL: `3600`

3. Подождите 5-30 минут для распространения DNS

---

## 🔒 Шаг 10: Установка SSL (HTTPS) - ВАЖНО!

```bash
# Устанавливаем Certbot
apt install -y certbot python3-certbot-nginx

# Получаем сертификат
certbot --nginx -d ваш_домен.ru -d www.ваш_домен.ru

# Автопродление
certbot renew --dry-run
```

---

## ✅ Шаг 11: Проверка работы

### Проверяем сайт:
```bash
curl http://ваш_ip_или_домен
```

### Проверяем отправку формы:
```bash
curl -X POST http://ваш_ip_или_домен/send.php \
  -H "Content-Type: application/json" \
  -d '{"Имя":"Тест","Телефон":"+79991234567"}'
```

Должно прийти сообщение в Telegram!

---

## 🔍 Диагностика проблем

### Смотрим логи Nginx:
```bash
tail -f /var/log/nginx/site_error.log
tail -f /var/log/nginx/site_access.log
```

### Смотрим логи PHP:
```bash
tail -f /var/log/php8.1-fpm.log
```

### Смотрим логи Python (если используете):
```bash
journalctl -u telegram-bot -f
```

### Проверяем права:
```bash
ls -la /var/www/html/
# Должно быть: www-data www-data
```

### Проверяем PHP:
```bash
systemctl status php8.1-fpm
```

---

## 🎯 Быстрый старт (копипаст для Ubuntu)

```bash
# 1. Обновляем систему
apt update && apt upgrade -y

# 2. Устанавливаем ПО
apt install -y nginx php-fpm php-curl php-json git

# 3. Загружаем сайт (замените на свой путь)
cd /var/www/html/
rm -rf *
# Загрузите файлы сюда через SCP или Git

# 4. Настраиваем права
chmod 755 -R .
chmod 644 index.html
chmod 755 send.php
touch ip_submissions.json
chmod 666 ip_submissions.json
chown -R www-data:www-data /var/www/html/

# 5. Редактируем токены
nano send.php
# Вставьте свой токен и chat_id

# 6. Настраиваем Nginx
nano /etc/nginx/sites-available/mysite
# Вставьте конфиг из Шага 5 (Вариант 1)

# 7. Активируем
ln -s /etc/nginx/sites-available/mysite /etc/nginx/sites-enabled/
rm /etc/nginx/sites-enabled/default
nginx -t
systemctl restart nginx

# 8. Firewall
ufw allow 'Nginx Full'
ufw allow OpenSSH
ufw enable

# 9. Проверяем
curl http://ваш_ip
```

---

## 📞 Поддержка

Если что-то не работает:
1. Проверьте логи (см. раздел "Диагностика")
2. Убедитесь что токен и chat_id правильные
3. Проверьте права доступа к файлам
4. Убедитесь что порт 80 открыт

---

## 🎉 Готово!

Ваш сайт должен работать по адресу: `http://ваш_ip` или `http://ваш_домен.ru`

Заявки будут приходить в Telegram!
