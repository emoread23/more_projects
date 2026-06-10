#!/usr/bin/env python3
import json
import sys
import os
import urllib.request
import urllib.parse
import datetime

print("Content-Type: application/json; charset=utf-8")
print("Access-Control-Allow-Origin: *")
print()

try:
    # Читаем JSON
    raw = sys.stdin.read()
    data = json.loads(raw)
    
    name = data.get('Имя', '').strip()
    phone = data.get('Телефон', '').strip()
    contact = data.get('ВК/Telegram', '').strip()
    
    if not name or not phone:
        print(json.dumps({'ok': False, 'error': 'Заполните имя и телефон'}))
        sys.exit(0)
    
    # ЛОГИРОВАНИЕ: Получаем IP адрес (для CGI скрипта)
    ip = os.environ.get('HTTP_CF_CONNECTING_IP') or \
         os.environ.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip() or \
         os.environ.get('REMOTE_ADDR', 'Неизвестно')
    ip = ip.strip()
    
    # ЛОГИРОВАНИЕ: Получаем браузер и устройство
    user_agent = os.environ.get('HTTP_USER_AGENT', 'Неизвестно')
    
    # Определяем браузер
    browser = 'Неизвестно'
    if 'Chrome' in user_agent and 'Chromium' not in user_agent:
        browser = 'Chrome'
    elif 'Firefox' in user_agent:
        browser = 'Firefox'
    elif 'Safari' in user_agent and 'Chrome' not in user_agent:
        browser = 'Safari'
    elif 'Edge' in user_agent or 'Edg' in user_agent:
        browser = 'Edge'
    elif 'Opera' in user_agent or 'OPR' in user_agent:
        browser = 'Opera'
    
    # Определяем устройство
    device = 'Неизвестно'
    if 'Mobile' in user_agent or 'Android' in user_agent:
        device = 'Мобильный'
    elif 'Tablet' in user_agent or 'iPad' in user_agent:
        device = 'Планшет'
    else:
        device = 'Десктоп'
    
    # ЛОГИРОВАНИЕ: Получаем гео по IP
    geo = 'Не определено'
    try:
        geo_url = f"http://ip-api.com/json/{ip}?fields=country,city,isp"
        geo_response = urllib.request.urlopen(geo_url, timeout=5)
        geo_data = json.loads(geo_response.read().decode('utf-8'))
        if geo_data.get('status') == 'success':
            city = geo_data.get('city', '')
            country = geo_data.get('country', '')
            geo = f"{city}, {country}".strip(', ')
            if not geo:
                geo = 'Не определено'
    except:
        geo = 'Не определено'
    
    # Telegram
    BOT_TOKEN = "8205831359:AAHBk-BCmUMoLvmimaOJl1OReY3OfmBQ7dU"
    CHAT_ID = "-5121448835"
    
    message = f"""📝 <b>Новая заявка!</b>

👤 <b>Имя:</b> {name}
📱 <b>Телефон:</b> {phone}"""
    
    if contact:
        message += f"\n🔗 <b>ВК/Telegram:</b> {contact}"
    
    # Добавляем логи
    message += f"""

━━━━━ ЛОГИ ━━━━━
🌐 <b>IP адрес:</b> {ip}
📍 <b>Геолокация:</b> {geo}
🌍 <b>Браузер:</b> {browser}
📱 <b>Устройство:</b> {device}
⏰ <b>Время:</b> {datetime.datetime.now().strftime('%d.%m.%Y %H:%M:%S')} (UTC+3)"""
    
    # Отправка
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    post_data = urllib.parse.urlencode({
        'chat_id': CHAT_ID,
        'text': message,
        'parse_mode': 'HTML'
    }).encode('utf-8')
    
    req = urllib.request.Request(url, data=post_data)
    response = urllib.request.urlopen(req, timeout=10)
    result = json.loads(response.read().decode('utf-8'))
    
    if result.get('ok'):
        print(json.dumps({'ok': True, 'message': '✅ Заявка отправлена!'}))
    else:
        print(json.dumps({'ok': False, 'error': '❌ Ошибка отправки'}))
        
except Exception as e:
    print(json.dumps({'ok': False, 'error': '❌ Ошибка сервера'}))
