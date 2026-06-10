#!/usr/bin/env python3
"""
HTTP сервер с поддержкой POST запросов для формы заявки.
Запускать: python server.py
"""
import http.server
import socketserver
import os
import json
import urllib.parse
import urllib.request
import urllib.error
import datetime
import sys
import time

PORT = 8000

def save_local(name, phone, contact, ip, geo, browser, device):
    """Сохраняет заявку в локальный файл если Telegram недоступен"""
    try:
        local_file = 'local_submissions.json'
        submissions = []
        if os.path.exists(local_file):
            with open(local_file, 'r', encoding='utf-8') as f:
                submissions = json.load(f)
        
        submission = {
            'name': name,
            'phone': phone,
            'contact': contact,
            'ip': ip,
            'geo': geo,
            'browser': browser,
            'device': device,
            'time': datetime.datetime.now().strftime('%d.%m.%Y %H:%M:%S')
        }
        submissions.append(submission)
        
        with open(local_file, 'w', encoding='utf-8') as f:
            json.dump(submissions, f, ensure_ascii=False, indent=2)
        
        print(f"Заявка сохранена локально: {name} - {phone}", flush=True)
    except Exception as e:
        print(f"Ошибка сохранения: {e}", flush=True)

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory='.', **kwargs)
    
    def do_POST(self):
        """Обработка POST запросов"""
        path = self.path.split('?')[0]
        
        # Разрешаем POST на /send.py, /send.php, или корень
        if path in ['/send.py', '/send.php', '/user-website-api/form/', '/']:
            self.handle_form_submission()
        else:
            self.send_error(404, 'Not Found')
    
    def handle_form_submission(self):
        """Обработка отправки формы"""
        try:
            # Читаем данные
            content_length = int(self.headers.get('Content-Length', 0))
            raw_data = self.rfile.read(content_length)
            
            # Определяем формат данных
            content_type = self.headers.get('Content-Type', '')
            data = {}
            
            if 'application/json' in content_type:
                # JSON
                data = json.loads(raw_data.decode('utf-8'))
            else:
                # Form data или plain text
                try:
                    data = json.loads(raw_data.decode('utf-8'))
                except:
                    parsed = urllib.parse.parse_qs(raw_data.decode('utf-8'))
                    data = {k: v[0] for k, v in parsed.items()}
            
            # ВАЖНО: Исправленная валидация!
            name = data.get('Имя', data.get('name', '')).strip()
            phone = data.get('Телефон', data.get('phone', data.get('Телефон', ''))).strip()
            
            # Логируем что получили (для отладки)
            print(f"Получено: Имя='{name}', Телефон='{phone}'", flush=True)
            
            # ЛОГИРОВАНИЕ: Получаем IP адрес
            ip = self.headers.get('X-Forwarded-For', self.client_address[0]).split(',')[0].strip()
            
            # ЛОГИРОВАНИЕ: Получаем браузер и устройство
            user_agent = self.headers.get('User-Agent', 'Неизвестно')
            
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
            
            # ЛОГИРОВАНИЕ: Получаем гео по IP (используем простой сервис)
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
            
            # Telegram отправка (токен и чат можно задать через переменные окружения)
            BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN') or "8205831359:AAHBk-BCmUMoLvmimaOJl1OReY3OfmBQ7dU"
            CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID') or "-5121448835"
            
            message = f"""📝 Новая заявка!

👤 Имя: {name if name else 'Не указано'}
📱 Телефон: {phone if phone else 'Не указано'}"""
            
            contact = data.get('ВК/Telegram', data.get('contact', '')).strip()
            if contact:
                message += f"\n🔗 ВК/Telegram: {contact}"
            
            # Добавляем логи (НЕ показываем в форме, только в Telegram)
            message += f"""

━━━━━ ЛОГИ ━━━━━
🌐 IP адрес: {ip}
📍 Геолокация: {geo}
🌍 Браузер: {browser}
📱 Устройство: {device}
⏰ Время: {datetime.datetime.now().strftime('%d.%m.%Y %H:%M:%S')} (UTC+3)"""
            
            # Отправляем в Telegram с увеличенным таймаутом
            url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
            post_data = urllib.parse.urlencode({
                'chat_id': CHAT_ID,
                'text': message,
                'parse_mode': 'HTML'
            }).encode('utf-8')
            
            try:
                # Увеличиваем таймаут до 30 секунд
                req = urllib.request.Request(url, data=post_data)
                # Создаем opener с настройками таймаута
                opener = urllib.request.build_opener()
                opener.addheaders = [('User-Agent', 'Mozilla/5.0')]
                resp = opener.open(req, timeout=30)
                result = json.loads(resp.read().decode('utf-8'))
                
                if result.get('ok'):
                    response = {'ok': True, 'message': '✅ Заявка отправлена!'}
                else:
                    # Если Telegram вернул ошибку - сохраняем локально
                    print(f"Telegram error: {result}", flush=True)
                    save_local(name, phone, contact, ip, geo, browser, device)
                    response = {'ok': True, 'message': '✅ Заявка сохранена! (Telegram временно недоступен)'}
            except urllib.error.HTTPError as e:
                print(f"HTTP Error: {e.code} - {e.reason}", flush=True)
                save_local(name, phone, contact, ip, geo, browser, device)
                response = {'ok': True, 'message': '✅ Заявка сохранена! (Telegram временно недоступен)'}
            except urllib.error.URLError as e:
                print(f"URL Error: {e.reason}", flush=True)
                save_local(name, phone, contact, ip, geo, browser, device)
                response = {'ok': True, 'message': '✅ Заявка сохранена! (Telegram временно недоступен)'}
            except Exception as e:
                error_msg = str(e)
                print(f"Telegram error: {error_msg}", flush=True)
                # Сохраняем заявку локально если Telegram недоступен
                save_local(name, phone, contact, ip, geo, browser, device)
                response = {'ok': True, 'message': '✅ Заявка сохранена! (Telegram временно недоступен)'}
        
        except Exception as e:
            print(f"Ошибка: {str(e)}", flush=True)
            response = {'ok': False, 'error': f'❌ Ошибка сервера: {str(e)}'}
        
        # Отправляем ответ
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
    
    def end_headers(self):
        # Добавляем CORS заголовки для всех запросов
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()
    
    def do_OPTIONS(self):
        # Обработка preflight запросов
        self.send_response(200)
        self.end_headers()

# Настройка PORT из аргументов командной строки
if len(sys.argv) > 1:
    try:
        PORT = int(sys.argv[1])
    except:
        pass

print(f"🚀 Сервер запущен на http://localhost:{PORT}")
print(f"📁 Раздача файлов из: {os.getcwd()}")
print(f"✅ POST запросы поддерживаются!")
print(f"\nДля остановки нажмите Ctrl+C")

with socketserver.TCPServer(("", PORT), Handler) as httpd:
    httpd.serve_forever()
