import asyncio
import re
from aiogram import Bot, Dispatcher, types
import aiosqlite
from aiogram.client.default import DefaultBotProperties
from datetime import datetime, timedelta
from aiogram import F
import random
import string
import os
from PIL import Image, ImageDraw, ImageFont
from aiogram.types import FSInputFile

API_TOKEN = '8570073977:AAE2EfTlEZP5po_Q2TFtEE2i5GRXKNfmJEs'  # <-- Вставь сюда токен
PROFIT_GROUP_ID = -1003517127265   # <-- ID группы с профитами (для группы с темами - тот же ID!)
COMMAND_GROUP_ID = -1003517127265  # <-- ID группы с командами (для группы с темами - тот же ID!)

# Если у группы есть темы и нужно отправлять в конкретную тему, укажи message_thread_id:
# PROFIT_TOPIC_ID = 12345  # <-- ID темы "Профиты" (необязательно, если None - отправка в основную тему)
# COMMAND_TOPIC_ID = 12346  # <-- ID темы для команд (необязательно)
PROFIT_TOPIC_ID = 7  # <-- Укажи ID темы, если нужно отправлять в конкретную тему
COMMAND_TOPIC_ID = 1  # <-- Укажи ID темы, если нужно отправлять в конкретную тему

ADMIN_IDS = [7462759132, 384524598]  # <-- Вставь сюда свой Telegram user_id (можно несколько через запятую)

DB_PATH = 'profits.db'

# Курс: сколько рублей за 1 доллар. Можно переопределить переменной окружения RUB_PER_USD
RUB_PER_USD = float(os.getenv('RUB_PER_USD', '90'))

# --- НАСТРОЙКИ КООРДИНАТ ТЕКСТА ---
# Координаты центральных точек для размещения текста на изображении (x, y)
# ВОРКЕР - центральная точка для никнейма
WORKER_CENTER = (480, 405)
# СУММА - центральная точка для суммы
AMOUNT_CENTER = (1500, 410)
# СЕРВИС - центральная точка для сервиса
SERVICE_CENTER = (980, 705)

# Координаты для длинных текстов (больше 12 символов)
# ВОРКЕР - центральная точка для длинного никнейма
WORKER_CENTER_LONG = (480, 420)
# СУММА - центральная точка для длинной суммы
AMOUNT_CENTER_LONG = (1500, 410)
# СЕРВИС - центральная точка для длинного сервиса
SERVICE_CENTER_LONG = (990, 705)

# Размеры шрифтов
FONT_SIZE_LARGE = 80
FONT_SIZE_MEDIUM = 90

# --- SQL ---
CREATE_TABLE = '''
CREATE TABLE IF NOT EXISTS profits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    worker TEXT NOT NULL,
    service TEXT NOT NULL,
    amount INTEGER NOT NULL,
    dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
'''

INSERT_PROFIT = 'INSERT INTO profits (worker, service, amount) VALUES (?, ?, ?);'

CREATE_TEAM_MEMBERS = '''
CREATE TABLE IF NOT EXISTS team_members (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    joined_at TEXT
);
'''

CREATE_SETTINGS = '''
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
'''

# --- PROFIT PARSER ---
# Принимаем формат с символом валюты: ₽ или $
PROFIT_REGEX = re.compile(r'Воркер: (@\w+)\s+├ Сервис: ([^\n]+)\s+└ Сумма: ([\d\s]+)\s*([₽$])', re.MULTILINE)

# --- BOT ---
bot = Bot(token=API_TOKEN, default=DefaultBotProperties(parse_mode='HTML'))
dp = Dispatcher()

STICKER_ID = 'CAACAgIAAxkBAAEQiY5ob7dtulJqTbk0AksoA6sXZb920wACA14AAl-8uUljrTB_k-2bjTYE'
PHOTO_PATH = 'photo.png'  # Путь к фото для постов с профитами

def create_profit_image(worker, service, amount):
    """Создает изображение с профитом, накладывая текст на photo.png"""
    try:
        # Открываем базовое изображение
        img = Image.open(PHOTO_PATH)
        
        # Создаем объект для рисования
        draw = ImageDraw.Draw(img)
        
        # Настройки шрифта (толстые шрифты)
        try:
            # Пытаемся использовать самый толстый Arial Black
            font_large = ImageFont.truetype("ariblk.ttf", FONT_SIZE_LARGE)
            font_medium = ImageFont.truetype("ariblk.ttf", FONT_SIZE_MEDIUM)
        except:
            try:
                # Если Arial Black не найден, используем Arial Bold
                font_large = ImageFont.truetype("arialbd.ttf", FONT_SIZE_LARGE)
                font_medium = ImageFont.truetype("arialbd.ttf", FONT_SIZE_MEDIUM)
            except:
                try:
                    # Пытаемся использовать Calibri Bold
                    font_large = ImageFont.truetype("calibrib.ttf", FONT_SIZE_LARGE)
                    font_medium = ImageFont.truetype("calibrib.ttf", FONT_SIZE_MEDIUM)
                except:
                    try:
                        # Пытаемся использовать Verdana Bold
                        font_large = ImageFont.truetype("verdanab.ttf", FONT_SIZE_LARGE)
                        font_medium = ImageFont.truetype("verdanab.ttf", FONT_SIZE_MEDIUM)
                    except:
                        try:
                            # Пытаемся использовать Impact (очень толстый)
                            font_large = ImageFont.truetype("impact.ttf", FONT_SIZE_LARGE)
                            font_medium = ImageFont.truetype("impact.ttf", FONT_SIZE_MEDIUM)
                        except:
                            # Если не найден, используем стандартный
                            font_large = ImageFont.load_default()
                            font_medium = ImageFont.load_default()
        
        # Убираем @ из никнейма и переводим в верхний регистр
        worker_display = worker.lstrip('@').upper()
        
        # Переводим сервис в верхний регистр и убираем X2, X3, X4
        service_upper = service.upper()
        # Убираем X1, X2, X3, X4 из названия сервиса (более надежная очистка)
        service_upper = service_upper.replace('X1', '').replace('X2', '').replace('X3', '').replace('X4', '').replace('X5', '').replace('X6', '').replace('X7', '').replace('X8', '').replace('X9', '').strip()
        # Убираем лишние пробелы, которые могли остаться после удаления
        service_upper = ' '.join(service_upper.split())
        
        # Отладочная информация (можно убрать позже)
        print(f"Оригинальный сервис: '{service}'")
        print(f"Очищенный сервис: '{service_upper}'")
        
        # Цвета для текста (фиолетовый)
        text_color = (190, 0, 254)  # RGB (190,0,254), HEX: #be00fe
        outline_color = (0, 0, 0)   # Черный для обводки
        
        # Используем настройки координат из конфига
        worker_center = WORKER_CENTER
        amount_center = AMOUNT_CENTER
        service_center = SERVICE_CENTER
        
        # Функция для рисования текста по центру (без обводки) с автоматическим уменьшением
        def draw_text_centered(draw, text, center_pos, font, text_color, max_chars=12, long_pos=None):
            x_center, y_center = center_pos
            
            # Если текст длиннее max_chars символов, уменьшаем шрифт и используем другие координаты
            current_font = font
            if len(text) > max_chars:
                # Используем координаты для длинных текстов, если они указаны
                if long_pos:
                    x_center, y_center = long_pos
                # Уменьшаем размер шрифта пропорционально, но не меньше 70% от оригинала
                scale_factor = max(0.7, max_chars / len(text))
                new_size = int(font.size * scale_factor)
                try:
                    # Используем точно тот же шрифт, что и оригинальный, но с меньшим размером
                    # Получаем путь к оригинальному шрифту
                    font_path = font.path if hasattr(font, 'path') else None
                    if font_path:
                        current_font = ImageFont.truetype(font_path, new_size)
                    else:
                        # Если не можем получить путь, используем оригинальный шрифт
                        current_font = font
                except:
                    # Если не удалось создать новый шрифт, используем оригинальный
                    current_font = font
            
            # Получаем размеры текста с текущим шрифтом
            bbox = draw.textbbox((0, 0), text, font=current_font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Вычисляем позицию для центрирования
            x = x_center - text_width // 2
            
            # Используем фиксированную базовую линию для предотвращения смещения
            # Получаем размеры оригинального шрифта для сравнения
            orig_bbox = draw.textbbox((0, 0), text, font=font)
            orig_height = orig_bbox[3] - orig_bbox[1]
            
            # Используем фиксированную позицию Y для предотвращения смещения
            # Вычисляем базовую линию для оригинального шрифта
            y = y_center - (orig_height // 2)
            
            # Рисуем только основной текст без обводки
            draw.text((x, y), text, font=current_font, fill=text_color)
        
        # Рисуем текст в ячейках по центру
        draw_text_centered(draw, worker_display, worker_center, font_large, text_color, 12, WORKER_CENTER_LONG)
        draw_text_centered(draw, f"{amount:,}$", amount_center, font_large, text_color, 12, AMOUNT_CENTER_LONG)
        draw_text_centered(draw, service_upper, service_center, font_medium, text_color, 12, SERVICE_CENTER_LONG)
        
        # Сохраняем временное изображение
        temp_path = f"temp_profit_{random.randint(1000, 9999)}.png"
        img.save(temp_path)
        return temp_path
        
    except Exception as e:
        print(f"Ошибка создания изображения: {e}")
        return None

def parse_profit(text):
    match = PROFIT_REGEX.search(text)
    if match:
        worker = match.group(1)
        service = match.group(2).strip()
        amount_num = int(match.group(3).replace(' ', ''))
        currency_symbol = match.group(4)
        # Конвертируем рубли в доллары по курсу RUB_PER_USD
        if currency_symbol == '₽':
            amount_usd = int(round(amount_num / RUB_PER_USD))
        else:
            amount_usd = amount_num
        return worker, service, amount_usd
    return None

def pluralize_profit(n):
    n = abs(n)
    if n % 10 == 1 and n % 100 != 11:
        return 'профит'
    elif 2 <= n % 10 <= 4 and (n % 100 < 10 or n % 100 >= 20):
        return 'профита'
    else:
        return 'профитов'

@dp.message()
async def handle_message(message: types.Message):
    # Получаем ID темы из сообщения (если есть)
    # В aiogram может быть message_thread_id, topic_id или thread_id
    message_topic_id = None
    if hasattr(message, 'message_thread_id') and message.message_thread_id:
        message_topic_id = message.message_thread_id
    elif hasattr(message, 'topic_id') and message.topic_id:
        message_topic_id = message.topic_id
    elif hasattr(message, 'thread_id') and message.thread_id:
        message_topic_id = message.thread_id
    # Также проверяем, является ли чат форумом
    is_forum = getattr(message.chat, 'is_forum', False)
    
    # Парсим профиты только из PROFIT_GROUP_ID и из нужной темы (если указана)
    is_profit_topic = (message.chat.id == PROFIT_GROUP_ID and 
                      (PROFIT_TOPIC_ID is None or message_topic_id == PROFIT_TOPIC_ID))
    
    # Проверяем, является ли сообщение профитом
    if is_profit_topic:
        parsed = parse_profit(message.text or '')
        if parsed:
            worker, service, amount = parsed
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute(INSERT_PROFIT, (worker, service, amount))
                await db.commit()
                # Считаем всего профитов у воркера
                cursor = await db.execute('SELECT COUNT(*) FROM profits WHERE worker = ?', (worker,))
                count = (await cursor.fetchone())[0]
            # Для текстового описания используем никнейм с @
            worker_display_text = worker if worker.startswith('@') else f'@{worker}'
            post = f"⚡️ Новый профит!\n\n" \
                   f"┌ Воркер: {worker_display_text}\n" \
                   f"├ Сервис: {service}\n" \
                   f"└ Сумма: {amount:,}$\n\n" \
                   f"📈 Всего {pluralize_profit(count)}: {count}"
            
            # Создаем изображение с профитом
            profit_image_path = create_profit_image(worker, service, amount)
            
            if profit_image_path:
                # Отправляем сгенерированное изображение в чат профитов
                photo = FSInputFile(profit_image_path)
                send_kwargs = {'message_thread_id': PROFIT_TOPIC_ID} if PROFIT_TOPIC_ID else {}
                await bot.send_photo(PROFIT_GROUP_ID, photo, caption=post.replace(',', ' '), **send_kwargs)
                
                # Отправляем стикер и сгенерированное изображение в командный чат
                send_kwargs_cmd = {'message_thread_id': COMMAND_TOPIC_ID} if COMMAND_TOPIC_ID else {}
                await bot.send_sticker(COMMAND_GROUP_ID, STICKER_ID, **send_kwargs_cmd)
                photo = FSInputFile(profit_image_path)
                await bot.send_photo(COMMAND_GROUP_ID, photo, caption=post.replace(',', ' '), **send_kwargs_cmd)
                
                # Удаляем временный файл
                try:
                    os.remove(profit_image_path)
                except:
                    pass
            else:
                # Если не удалось создать изображение, отправляем обычный текст
                send_kwargs = {'message_thread_id': PROFIT_TOPIC_ID} if PROFIT_TOPIC_ID else {}
                await bot.send_message(PROFIT_GROUP_ID, post.replace(',', ' '), **send_kwargs)
                send_kwargs_cmd = {'message_thread_id': COMMAND_TOPIC_ID} if COMMAND_TOPIC_ID else {}
                await bot.send_sticker(COMMAND_GROUP_ID, STICKER_ID, **send_kwargs_cmd)
                await bot.send_message(COMMAND_GROUP_ID, post.replace(',', ' '), **send_kwargs_cmd)
            return  # Выходим, если обработали профит
    
    # Команды только из COMMAND_GROUP_ID и из нужной темы (если указана), или из лички
    # Если COMMAND_TOPIC_ID указан, проверяем тему, иначе принимаем все сообщения из группы
    if COMMAND_TOPIC_ID is not None:
        # Если message_topic_id не определен (None), но чат - форум, возможно бот не может получить ID темы
        # В таком случае принимаем сообщения из группы (на случай проблем с получением ID темы)
        if message_topic_id is None and is_forum:
            is_command_topic = (message.chat.id == COMMAND_GROUP_ID)
        else:
            is_command_topic = (message.chat.id == COMMAND_GROUP_ID and message_topic_id == COMMAND_TOPIC_ID)
    else:
        is_command_topic = (message.chat.id == COMMAND_GROUP_ID)
    
    if (is_command_topic or message.chat.type == 'private') and message.text:
        if message.text.startswith('/topd'):
            await send_top_day(message)
        elif message.text.startswith('/topn'):
            await send_top_week(message)
        elif message.text.startswith('/topm'):
            await send_top_month(message)
        elif message.text.startswith('/top'):
            await send_top(message)
        elif message.text.startswith('/check'):
            await send_check(message)
        elif message.text.startswith('/allprofits'):
            await send_allprofits(message)
        elif message.text.startswith('/help'):
            await send_help(message)
        elif message.text.startswith('/add'):
            await admin_add_profit(message)
        elif message.text.startswith('/del'):
            await admin_del_profit(message)
        elif message.text.startswith('/g'):
            await admin_generate_codes(message)
        elif message.text.startswith('/testcoords'):
            await test_coordinates(message)
        elif message.text.startswith('/getid'):
            await get_chat_id(message)
        elif message.text.startswith('/debug'):
            # Временная отладочная команда
            try:
                model_dict = message.model_dump() if hasattr(message, 'model_dump') else {}
            except:
                model_dict = {}
            
            debug_info = (
                f"Chat ID: {message.chat.id}\n"
                f"Chat type: {message.chat.type}\n"
                f"Is forum: {getattr(message.chat, 'is_forum', False)}\n"
                f"Message thread ID: {getattr(message, 'message_thread_id', 'NOT FOUND')}\n"
                f"Topic ID: {getattr(message, 'topic_id', 'NOT FOUND')}\n"
                f"Thread ID: {getattr(message, 'thread_id', 'NOT FOUND')}\n"
                f"COMMAND_TOPIC_ID (config): {COMMAND_TOPIC_ID}\n"
                f"Message text: {message.text[:50] if message.text else 'None'}\n"
            )
            if 'message_thread_id' in model_dict:
                debug_info += f"message_thread_id in model: {model_dict.get('message_thread_id')}\n"
            await message.reply(f"<code>{debug_info}</code>", parse_mode='HTML')
    # Личка: профиль воркера
    if message.chat.type == 'private' and message.text and message.text.startswith('/start'):
        await send_worker_profile(message)
        return
    # Обработка новых участников в командном чате
    if message.chat.id == COMMAND_GROUP_ID and message.new_chat_members:
        async with aiosqlite.connect(DB_PATH) as db:
            for user in message.new_chat_members:
                # Только если ещё не записан
                cursor = await db.execute('SELECT 1 FROM team_members WHERE user_id = ?', (user.id,))
                if not await cursor.fetchone():
                    await db.execute('INSERT INTO team_members (user_id, username, joined_at) VALUES (?, ?, ?)', (user.id, user.username, datetime.now().isoformat()))
            await db.commit()

async def send_top(message):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute('''
            SELECT worker, SUM(amount) as total, COUNT(*) as count
            FROM profits
            GROUP BY worker
            ORDER BY total DESC
            LIMIT 10
        ''')
        rows = await cursor.fetchall()
        total_sum = 0
        medals = ['🥇', '🥈', '🥉']
        text = '👨‍💻 Топ воркеров за всё время:\n\n'
        for i, row in enumerate(rows):
            worker, total, count = row
            medal = medals[i] if i < 3 else '🔹'
            text += f"{medal} {worker} - {total:,}$ - {count} {pluralize_profit(count)}\n"
            total_sum += total
        # Общая сумма
        cursor2 = await db.execute('SELECT SUM(amount) FROM profits')
        all_sum = (await cursor2.fetchone())[0] or 0
        text += f"\n💰 Общая сумма профитов: {all_sum:,}$"
        await message.reply(text.replace(',', ' '))

async def send_top_day(message):
    today = datetime.now().date().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute('''
            SELECT worker, SUM(amount) as total, COUNT(*) as count
            FROM profits
            WHERE DATE(dt) = ?
            GROUP BY worker
            ORDER BY total DESC
            LIMIT 10
        ''', (today,))
        rows = await cursor.fetchall()
        medals = ['🥇', '🥈', '🥉']
        text = '👨‍💻 Топ воркеров за сегодня:\n\n'
        for i, row in enumerate(rows):
            worker, total, count = row
            medal = medals[i] if i < 3 else '🔹'
            text += f"{medal} {worker} - {total:,}$ - {count} {pluralize_profit(count)}\n"
        cursor2 = await db.execute('SELECT SUM(amount) FROM profits WHERE DATE(dt) = ?', (today,))
        day_sum = (await cursor2.fetchone())[0] or 0
        text += f"\n💰 Сумма профитов за сегодня: {day_sum:,}$"
        await message.reply(text.replace(',', ' '))

async def send_top_week(message):
    today = datetime.now().date()
    week_ago = (today - timedelta(days=7)).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute('''
            SELECT worker, SUM(amount) as total, COUNT(*) as count
            FROM profits
            WHERE DATE(dt) >= ?
            GROUP BY worker
            ORDER BY total DESC
            LIMIT 10
        ''', (week_ago,))
        rows = await cursor.fetchall()
        medals = ['🥇', '🥈', '🥉']
        text = '👨‍💻 Топ воркеров за неделю:\n\n'
        for i, row in enumerate(rows):
            worker, total, count = row
            medal = medals[i] if i < 3 else '🔹'
            text += f"{medal} {worker} - {total:,}$ - {count} {pluralize_profit(count)}\n"
        cursor2 = await db.execute('SELECT SUM(amount) FROM profits WHERE DATE(dt) >= ?', (week_ago,))
        week_sum = (await cursor2.fetchone())[0] or 0
        text += f"\n💰 Сумма профитов за неделю: {week_sum:,}$"
        await message.reply(text.replace(',', ' '))

async def send_top_month(message):
    today = datetime.now().date()
    month_ago = (today - timedelta(days=30)).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute('''
            SELECT worker, SUM(amount) as total, COUNT(*) as count
            FROM profits
            WHERE DATE(dt) >= ?
            GROUP BY worker
            ORDER BY total DESC
            LIMIT 10
        ''', (month_ago,))
        rows = await cursor.fetchall()
        medals = ['🥇', '🥈', '🥉']
        text = '👨‍💻 Топ воркеров за месяц:\n\n'
        for i, row in enumerate(rows):
            worker, total, count = row
            medal = medals[i] if i < 3 else '🔹'
            text += f"{medal} {worker} - {total:,}$ - {count} {pluralize_profit(count)}\n"
        cursor2 = await db.execute('SELECT SUM(amount) FROM profits WHERE DATE(dt) >= ?', (month_ago,))
        month_sum = (await cursor2.fetchone())[0] or 0
        text += f"\n💰 Сумма профитов за месяц: {month_sum:,}$"
        await message.reply(text.replace(',', ' '))

async def send_check(message):
    parts = message.text.split()
    if len(parts) < 2:
        await message.reply('Используй: /check @username')
        return
    username = parts[1]
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute('''
            SELECT SUM(amount), COUNT(*) FROM profits WHERE worker = ?
        ''', (username,))
        row = await cursor.fetchone()
        if row and row[1]:
            total, count = row
            text = (
                f"👤 <b>{username}</b> | "
                f"💰 <b>{total:,}$</b> | "
                f"🏆 <b>{count} {pluralize_profit(count)}</b>"
            )
            await message.reply(text.replace(',', ' '), parse_mode='HTML')
        else:
            await message.reply(f"{username}: нет профитов")

async def send_allprofits(message):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute('SELECT SUM(amount) FROM profits')
        total = (await cursor.fetchone())[0] or 0
        await message.reply(f"💰 Общая сумма профитов: {total:,}$".replace(',', ' '))

async def send_help(message):
    text = (
        '/top - топ-10 воркеров\n'
        '/topd - топ за день\n'
        '/topn - топ за неделю\n'
        '/topm - топ за месяц\n'
        '/check @username - сумма и кол-во профитов\n'
        '/allprofits - сумма профитов всей команды\n'
        '/getid - показать ID группы и темы\n'
        '/help - что умеет бот'
    )
    await message.reply(text)

async def admin_add_profit(message):
    if message.from_user.id not in ADMIN_IDS:
        await message.reply('Нет прав!')
        return
    parts = message.text.split()
    if len(parts) < 4:
        await message.reply('Используй: /add @ник сервис сумма')
        return
    worker = parts[1].lstrip('@')
    try:
        amount = int(parts[-1].replace(' ', ''))
    except Exception:
        await message.reply('Ошибка в сумме')
        return
    service = ' '.join(parts[2:-1])
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(INSERT_PROFIT, (f'@{worker}', service, amount))
        await db.commit()
        cursor = await db.execute('SELECT COUNT(*) FROM profits WHERE worker = ?', (f'@{worker}',))
        count = (await cursor.fetchone())[0]
    post = f"⚡️ Новый профит!\n\n" \
           f"┌ Воркер: @{worker}\n" \
           f"├ Сервис: {service}\n" \
           f"└ Сумма: {amount:,}$\n\n" \
           f"📈 Всего {pluralize_profit(count)}: {count}"
    
    # Создаем изображение с профитом
    profit_image_path = create_profit_image(f'@{worker}', service, amount)
    
    if profit_image_path:
        # Отправляем сгенерированное изображение в чат профитов
        photo = FSInputFile(profit_image_path)
        send_kwargs = {'message_thread_id': PROFIT_TOPIC_ID} if PROFIT_TOPIC_ID else {}
        await bot.send_photo(PROFIT_GROUP_ID, photo, caption=post.replace(',', ' '), **send_kwargs)
        
        # Отправляем стикер и сгенерированное изображение в командный чат
        send_kwargs_cmd = {'message_thread_id': COMMAND_TOPIC_ID} if COMMAND_TOPIC_ID else {}
        await bot.send_sticker(COMMAND_GROUP_ID, STICKER_ID, **send_kwargs_cmd)
        photo = FSInputFile(profit_image_path)
        await bot.send_photo(COMMAND_GROUP_ID, photo, caption=post.replace(',', ' '), **send_kwargs_cmd)
        
        # Удаляем временный файл
        try:
            os.remove(profit_image_path)
        except:
            pass
    else:
        # Если не удалось создать изображение, отправляем обычный текст
        send_kwargs = {'message_thread_id': PROFIT_TOPIC_ID} if PROFIT_TOPIC_ID else {}
        await bot.send_message(PROFIT_GROUP_ID, post.replace(',', ' '), **send_kwargs)
        send_kwargs_cmd = {'message_thread_id': COMMAND_TOPIC_ID} if COMMAND_TOPIC_ID else {}
        await bot.send_sticker(COMMAND_GROUP_ID, STICKER_ID, **send_kwargs_cmd)
        await bot.send_message(COMMAND_GROUP_ID, post.replace(',', ' '), **send_kwargs_cmd)
    await message.reply('Профит добавлен и опубликован!')

async def admin_del_profit(message):
    if message.from_user.id not in ADMIN_IDS:
        await message.reply('Нет прав')
        return
    parts = message.text.split()
    if len(parts) < 4:
        await message.reply('Используй: /del @ник сервис сумма')
        return
    worker = parts[1].lstrip('@')
    try:
        amount = int(parts[-1].replace(' ', ''))
    except Exception:
        await message.reply('Ошибка в сумме')
        return
    service = ' '.join(parts[2:-1])
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute('''
            SELECT id FROM profits WHERE worker = ? AND service = ? AND amount = ? ORDER BY dt DESC LIMIT 1''', (f'@{worker}', service, amount))
        row = await cursor.fetchone()
        if row:
            await db.execute('DELETE FROM profits WHERE id = ?', (row[0],))
            await db.commit()
            await message.reply(f'Удалено: @{worker}, {service}, {amount}$')
        else:
            await message.reply('Не найдено такой записи')

async def admin_generate_codes(message):
    if message.from_user.id not in ADMIN_IDS:
        await message.reply('Нет прав')
        return
    parts = message.text.split()
    if len(parts) < 2:
        await message.reply('Используй: /g {amount} (до 80)')
        return
    try:
        amount = int(parts[1])
        if amount < 1 or amount > 80:
            raise ValueError
    except Exception:
        await message.reply('Некорректное число (1-80)')
        return
    codes = []
    for _ in range(amount):
        left = ''.join(random.choices(string.digits, k=5))
        right1 = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        right2 = ''.join(random.choices(string.ascii_lowercase + string.digits, k=7))
        codes.append(f"#code{left}={right1}.{right2}")
    await message.reply('\n'.join(codes))

async def test_coordinates(message):
    """Тестирует текущие координаты текста"""
    if message.from_user.id not in ADMIN_IDS:
        await message.reply('Нет прав')
        return
    
    # Создаем тестовое изображение
    test_image_path = create_profit_image("@test_user", "Test Service", 1000)
    
    if test_image_path:
        # Показываем текущие настройки
        settings_text = (
            f"🔧 <b>Текущие настройки координат:</b>\n\n"
            f"📍 <b>ВОРКЕР (центр):</b> {WORKER_CENTER}\n"
            f"💰 <b>СУММА (центр):</b> {AMOUNT_CENTER}\n"
            f"🛠 <b>СЕРВИС (центр):</b> {SERVICE_CENTER}\n\n"
            f"📏 <b>Размеры шрифтов:</b>\n"
            f"• Большой: {FONT_SIZE_LARGE}px\n"
            f"• Средний: {FONT_SIZE_MEDIUM}px\n\n"
            f"💡 <b>Как изменить:</b>\n"
            f"Отредактируйте переменные в начале файла bot.py:\n"
            f"• WORKER_CENTER = (x, y) - центральная точка для никнейма\n"
            f"• AMOUNT_CENTER = (x, y) - центральная точка для суммы\n"
            f"• SERVICE_CENTER = (x, y) - центральная точка для сервиса\n"
            f"• FONT_SIZE_LARGE = размер\n"
            f"• FONT_SIZE_MEDIUM = размер\n\n"
            f"✨ <b>Теперь текст автоматически центрируется!</b>"
        )
        
        # Отправляем тестовое изображение
        photo = FSInputFile(test_image_path)
        await bot.send_photo(message.chat.id, photo, caption=settings_text, parse_mode='HTML')
        
        # Удаляем временный файл
        try:
            os.remove(test_image_path)
        except:
            pass
    else:
        await message.reply('❌ Ошибка создания тестового изображения')

async def get_chat_id(message):
    """Показывает ID группы и темы (если есть)"""
    chat_id = message.chat.id
    topic_id = getattr(message, 'message_thread_id', None) or getattr(message, 'topic_id', None)
    
    text = (
        f"🆔 <b>ID группы:</b> <code>{chat_id}</code>\n"
    )
    
    # Дополнительная информация для отладки
    has_thread_id = hasattr(message, 'message_thread_id')
    has_topic_id = hasattr(message, 'topic_id')
    
    if topic_id:
        text += f"📌 <b>ID темы:</b> <code>{topic_id}</code>\n"
        text += f"🔍 <b>Отладка:</b> message_thread_id={has_thread_id}, topic_id={has_topic_id}\n\n"
        text += f"💡 <b>Для использования в коде:</b>\n"
        text += f"<code>COMMAND_GROUP_ID = {chat_id}</code>\n"
        text += f"<code>COMMAND_TOPIC_ID = {topic_id}</code>"
    else:
        text += f"📌 <b>ID темы:</b> <i>не найдено</i>\n"
        text += f"🔍 <b>Отладка:</b> message_thread_id={has_thread_id}, topic_id={has_topic_id}\n"
        text += f"💡 <b>Подсказка:</b> Если сообщение из темы, но ID не показывается, проверь права бота\n\n"
        text += f"💡 <b>Для использования в коде:</b>\n"
        text += f"<code>COMMAND_GROUP_ID = {chat_id}</code>\n"
        text += f"<code>COMMAND_TOPIC_ID = None</code>  # (если нужно отправлять в тему, укажи её ID)"
    
    await message.reply(text, parse_mode='HTML')

async def send_worker_profile(message):
    username = message.from_user.username
    user_id = message.from_user.id
    if not username:
        await message.reply('У тебя не установлен username в Telegram!')
        return
    worker = f'@{username}'
    async with aiosqlite.connect(DB_PATH) as db:
        # Дата входа в команду
        cursor = await db.execute('SELECT joined_at FROM team_members WHERE user_id = ?', (user_id,))
        row = await cursor.fetchone()
        if row and row[0]:
            joined_at = datetime.fromisoformat(row[0])
            days_in_team = (datetime.now().date() - joined_at.date()).days + 1
            if days_in_team < 1:
                days_in_team = 1
        else:
            days_in_team = 0
        # Общая сумма и количество
        cursor = await db.execute('SELECT SUM(amount), COUNT(*), MIN(dt) FROM profits WHERE worker = ?', (worker,))
        row = await cursor.fetchone()
        total, count, first_dt = row if row else (0, 0, None)
        # Сумма за день
        today = datetime.now().date()
        cursor = await db.execute('SELECT SUM(amount) FROM profits WHERE worker = ? AND DATE(dt) = ?', (worker, today.isoformat()))
        day_sum = (await cursor.fetchone())[0] or 0
        # Сумма за неделю
        week_ago = (today - timedelta(days=7)).isoformat()
        cursor = await db.execute('SELECT SUM(amount) FROM profits WHERE worker = ? AND DATE(dt) >= ?', (worker, week_ago))
        week_sum = (await cursor.fetchone())[0] or 0
        # Сумма за месяц
        month_ago = (today - timedelta(days=30)).isoformat()
        cursor = await db.execute('SELECT SUM(amount) FROM profits WHERE worker = ? AND DATE(dt) >= ?', (worker, month_ago))
        month_sum = (await cursor.fetchone())[0] or 0
        # Место в рейтинге
        cursor = await db.execute('''
            SELECT worker, SUM(amount) as total FROM profits GROUP BY worker ORDER BY total DESC
        ''')
        leaderboard = await cursor.fetchall()
        rank = None
        for i, (w, _) in enumerate(leaderboard, 1):
            if w == worker:
                rank = i
                break
        # Формируем текст
        text = (
            f'🪪 <b>Ваш ID:</b> <code>{user_id}</code>\n'
            f'⏳ В команде уже <b>{days_in_team}</b> {"дней" if days_in_team != 1 else "день"}\n\n'
            f'💸 <b>Общая сумма профитов:</b> {total or 0:,}$\n'
            f'╭• За день: {day_sum or 0:,}$\n'
            f'├• За неделю: {week_sum or 0:,}$\n'
            f'╰• За месяц: {month_sum or 0:,}$\n\n'
            f'🥇 Вы на <b>{rank if rank else "-"}</b> месте в общем рейтинге!'
        )
        await message.reply(text.replace(',', ' '), parse_mode='HTML')

async def on_startup():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(CREATE_TABLE)
        await db.execute(CREATE_TEAM_MEMBERS)
        await db.execute(CREATE_SETTINGS)
        # Одноразовая миграция: если база ещё в рублях, конвертируем её в доллары
        cursor = await db.execute("SELECT value FROM settings WHERE key = 'base_currency'")
        row = await cursor.fetchone()
        base_currency = row[0] if row else None
        if not base_currency:
            # Считаем, что старая база была в рублях
            await db.execute('UPDATE profits SET amount = CAST(ROUND(amount / ?) AS INTEGER)', (RUB_PER_USD,))
            await db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('base_currency', 'USD')")
        await db.commit()

async def main():
    await on_startup()
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main()) 