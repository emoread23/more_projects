#!/usr/bin/env python3
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import urllib.parse
import urllib.request
import datetime
import os
import time

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        print(f"DEBUG: POST request received", flush=True)
        print(f"DEBUG: Path = {self.path}", flush=True)
        print(f"DEBUG: Headers = {dict(self.headers)}", flush=True)
        try:
            # ЛОГИРОВАНИЕ: Получаем IP адрес
            ip = self.headers.get('X-Forwarded-For', self.client_address[0]).split(',')[0].strip()
            
            # Проверяем ограничение по IP (24 часа)
            ip_file = 'ip_submissions.json'
            submissions = {}
            
            if os.path.exists(ip_file):
                with open(ip_file, 'r') as f:
                    submissions = json.load(f)
            
            now = time.time()
            twenty_four_hours_ago = now - (24 * 60 * 60)
            
            if ip in submissions and submissions[ip] > twenty_four_hours_ago:
                # IP уже отправлял заявку в последние 24 часа
                time_left = submissions[ip] + (24 * 60 * 60) - now
                hours_left = int(time_left / 3600) + 1
                
                response = {
                    'ok': False, 
                    'error': f'Заявка уже была отправлена с этого адреса. Попробуйте через {hours_left} ч.',
                    'blocked': True
                }
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
                return
            
            # Читаем данные
            content_length = int(self.headers.get('Content-Length', 0))
            print(f"DEBUG: Content-Length = {content_length}", flush=True)
            print(f"DEBUG: Headers = {dict(self.headers)}", flush=True)
            print(f"DEBUG: About to check content_length", flush=True)
            
            if content_length == 0:
                print(f"DEBUG: Content-Length is 0, no data to read", flush=True)
                raise Exception("No data received")
            
            print(f"DEBUG: Starting to read data", flush=True)
            # Читаем данные порциями, чтобы избежать проблем с Connection: close
            raw_data = b''
            remaining = content_length
            print(f"DEBUG: Entering while loop, remaining={remaining}", flush=True)
            while remaining > 0:
                print(f"DEBUG: Reading chunk, remaining={remaining}", flush=True)
                chunk = self.rfile.read(min(remaining, 8192))
                print(f"DEBUG: Got chunk of length {len(chunk)}", flush=True)
                if not chunk:
                    print(f"DEBUG: No more data, read {len(raw_data)} of {content_length}", flush=True)
                    break
                raw_data += chunk
                remaining -= len(chunk)
            
            print(f"DEBUG: Raw data length = {len(raw_data)}", flush=True)
            print(f"DEBUG: Raw data = {raw_data}", flush=True)
            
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
            
            # Telegram отправка
            BOT_TOKEN = "8205831359:AAHBk-BCmUMoLvmimaOJl1OReY3OfmBQ7dU"
            CHAT_ID = "-5237449923"
            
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
            
            # Отправляем в Telegram
            url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
            post_data = urllib.parse.urlencode({
                'chat_id': CHAT_ID,
                'text': message,
                'parse_mode': 'HTML'
            }).encode('utf-8')
            
            req = urllib.request.Request(url, data=post_data)
            resp = urllib.request.urlopen(req, timeout=10)
            result = json.loads(resp.read().decode('utf-8'))
            
            if result.get('ok'):
                # Сохраняем IP и время отправки
                submissions[ip] = now
                with open(ip_file, 'w') as f:
                    json.dump(submissions, f)
                
                response = {'ok': True, 'message': '✅ Заявка отправлена!'}
            else:
                response = {'ok': False, 'error': '❌ Ошибка отправки'}
        
        except Exception as e:
            import traceback
            print(f"Ошибка: {str(e)}", flush=True)
            print(f"Traceback:", flush=True)
            traceback.print_exc()
            response = {'ok': False, 'error': '❌ Ошибка сервера'}
        
        # Отправляем ответ
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))

# Запускаем сервер
if __name__ == '__main__':
    server = HTTPServer(('0.0.0.0', 9000), Handler)
    print("✅ Сервер запущен на порту 9000 (все интерфейсы)")
    server.serve_forever()
