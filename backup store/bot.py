import asyncio
from typing import Dict, Literal
import os
import sys
import logging
import time
import hmac
import hashlib
import base64
import json
import re
import aiosqlite
import requests
import random
import string
import zipfile
import tempfile
from datetime import datetime, timezone
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv
from aiogram.exceptions import TelegramBadRequest

from database import Database
from keyboards import *
from translations import get_text, TRANSLATIONS
from heleket_payment import get_heleket_wallet_address, check_heleket_payment, HELEKET_NETWORK_MAP

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
# Безопасная обработка ADMIN_IDS
admin_ids_str = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = []
if admin_ids_str:
    for x in admin_ids_str.split(","):
        x = x.strip()
        if x:
            try:
                ADMIN_IDS.append(int(x))
            except ValueError:
                logger.warning(f"Invalid admin ID: {x}")

# Добавляем дополнительного админа
if 7286759698 not in ADMIN_IDS:
    ADMIN_IDS.append(7286759698)

CHANNEL_ID = os.getenv("CHANNEL_ID", "")
REVIEWS_CHANNEL_ID = os.getenv("REVIEWS_CHANNEL_ID", "")
LOG_CHAT_ID = os.getenv("LOG_CHAT_ID", "").strip()
SESSION_LOG_CHAT_ID = os.getenv("SESSION_LOG_CHAT_ID", "").strip()

LANGUAGE_DISPLAY_NAMES = {
    "ru": "Русский",
    "en": "English",
    "es": "Español",
    "ar": "Arabic"
}


def get_log_chat_id(chat_type: Literal["general", "sessions"] = "general"):
    """Возвращает ID нужного чата логов или None, если он не настроен"""
    target_chat_id = LOG_CHAT_ID
    if chat_type == "sessions":
        target_chat_id = SESSION_LOG_CHAT_ID or LOG_CHAT_ID
    
    if not target_chat_id:
        return None
    if target_chat_id.startswith("@"):
        return target_chat_id
    try:
        return int(target_chat_id)
    except ValueError:
        return target_chat_id


def format_user_log_info(user: dict | None, tg_user=None, include_language: bool = True) -> str:
    """Formats user information for logs"""
    if not user and not tg_user:
        return "<i>No data</i>"
    
    user_id = user.get('user_id') if user else (tg_user.id if tg_user else "—")
    username = (user.get('username') if user else None) or (tg_user.username if tg_user else None)
    if username:
        username_display = f"@{username.lstrip('@')}"
    else:
        username_display = f"<code>id{user_id}</code>"
    
    language = user.get('language') if user else None
    balance = user.get('balance') if user else None
    ref_balance = user.get('ref_balance') if user else None
    referrer_id = user.get('referrer_id') if user else None
    ref_count = user.get('ref_count') if user else None
    
    lines = [
        f"<b>ID:</b> <code>{user_id}</code>",
        f"<b>Username:</b> {username_display}",
    ]
    
    if include_language and language:
        lang_name = LANGUAGE_DISPLAY_NAMES.get(language, language)
        lines.append(f"<b>Language:</b> {lang_name}")
    if balance is not None:
        lines.append(f"<b>Balance:</b> <code>{float(balance):.2f}$</code>")
    if ref_balance is not None:
        lines.append(f"<b>Referral balance:</b> <code>{float(ref_balance):.2f}$</code>")
    if ref_count is not None:
        lines.append(f"<b>Referrals:</b> <code>{ref_count}</code>")
    
    if referrer_id:
        lines.append(f"<b>Referrer:</b> <code>ID {referrer_id}</code>")
    else:
        lines.append("<b>Referrer:</b> <i>none</i>")
    
    return "\n".join(lines)


async def send_log_message(
    text: str,
    filepath: str | None = None,
    chat_type: Literal["general", "sessions"] = "general"
):
    """Sends arbitrary message to log chat"""
    log_chat_id = get_log_chat_id(chat_type)
    if not log_chat_id:
        logger.debug(f"Log chat ID not configured for chat_type={chat_type}")
        return
    
    try:
        if filepath:
            await bot.send_document(
                chat_id=log_chat_id,
                document=FSInputFile(filepath),
                caption=text,
                parse_mode='HTML'
            )
        else:
            await bot.send_message(chat_id=log_chat_id, text=text, parse_mode='HTML')
    except TelegramBadRequest as e:
        # Обработка специфичных ошибок Telegram
        if "chat not found" in str(e).lower() or "chat_id is empty" in str(e).lower():
            logger.warning(f"Log chat not found or bot not added to chat: {log_chat_id}. Error: {e}")
        else:
            logger.error(f"Failed to send log message (TelegramBadRequest): {e}", exc_info=True)
    except Exception as error:
        logger.error(f"Failed to send log message: {error}", exc_info=True)


async def log_balance_topup(user_before: dict | None, user_after: dict | None, amount: float, source: str):
    """Log balance top-up"""
    if not user_after:
        return
    
    balance_before = float(user_before.get('balance', 0)) if user_before else 0.0
    balance_after = float(user_after.get('balance', 0))
    
    # Get referrer username if exists
    referrer_username = "none"
    if user_after.get('referrer_id'):
        referrer = await db.get_user(user_after['referrer_id'])
        if referrer and referrer.get('username'):
            referrer_username = f"@{referrer['username']}"
        else:
            referrer_username = f"ID {user_after['referrer_id']}"
    
    text = (
        f"<b>Balance top-up</b>\n"
        f"─────────────────────\n\n"
        f"<b>Source:</b> {source}\n"
        f"<b>Amount:</b> <code>+{amount:.2f}$</code>\n\n"
        f"<b>Balance:</b>\n"
        f"  Before: <code>{balance_before:.2f}$</code>\n"
        f"  After: <code>{balance_after:.2f}$</code>\n"
        f"  Change: <code>+{amount:.2f}$</code>\n\n"
        f"─────────────────────\n"
        f"<b>User</b>\n"
        f"─────────────────────\n"
        f"{format_user_log_info(user_after)}\n"
        f"<b>Referrer Username:</b> <i>{referrer_username}</i>"
    )
    
    await send_log_message(text)


async def log_new_user(user: dict | None, tg_user, referrer_id: int | None = None):
    """Log new user registration"""
    if not user:
        logger.warning("log_new_user called but user is None")
        return
    
    referrer_text = "❌ <i>No referrer</i>"
    if referrer_id:
        referrer_text = f"✅ <b>Referrer ID:</b> <code>{referrer_id}</code>"
    
    text = (
        f"🆕 <b>New User Registered</b>\n"
        f"─────────────────────\n\n"
        f"{referrer_text}\n\n"
        f"─────────────────────\n"
        f"<b>User Information</b>\n"
        f"─────────────────────\n"
        f"{format_user_log_info(user, tg_user, include_language=False)}"
    )
    
    logger.info(f"Logging new user registration: user_id={user.get('user_id')}, username={tg_user.username if tg_user else None}, referrer_id={referrer_id}")
    await send_log_message(text)


async def log_new_referral(referrer: dict | None, new_user_tg):
    """Log new referral for referrer"""
    if not referrer:
        return
    
    referrer_username = referrer.get('username')
    if referrer_username:
        referrer_display = f"@{referrer_username}"
    else:
        referrer_display = f"<code>ID {referrer.get('user_id')}</code>"
    
    new_user_username = new_user_tg.username
    if new_user_username:
        new_user_display = f"@{new_user_username}"
    else:
        new_user_display = f"<code>ID {new_user_tg.id}</code>"
    
    text = (
        f"👥 <b>New Referral</b>\n"
        f"─────────────────────\n\n"
        f"<b>Referrer:</b> {referrer_display}\n"
        f"<b>Referrer ID:</b> <code>{referrer.get('user_id')}</code>\n"
        f"<b>Total Referrals:</b> <code>{referrer.get('ref_count', 0)}</code>\n\n"
        f"<b>New Referral:</b> {new_user_display}\n"
        f"<b>New Referral ID:</b> <code>{new_user_tg.id}</code>"
    )
    
    await send_log_message(text)

# CryptoBot API настройки
CRYPTOBOT_API_TOKEN = os.getenv("CRYPTOBOT_API_TOKEN", "")
CRYPTOBOT_API_URL = "https://pay.crypt.bot/api/"

# Heleket API настройки
HELEKET_API_KEY = os.getenv("HELEKET_API_KEY", "")
if HELEKET_API_KEY: HELEKET_API_KEY = HELEKET_API_KEY.strip().strip('"').strip("'")

HELEKET_API_URL = "https://api.heleket.io/api/v1"

# Логирование ключей (безопасно, только часть)
if HELEKET_API_KEY:
    logger.info(f"HELEKET_API_KEY loaded: {HELEKET_API_KEY[:5]}...{HELEKET_API_KEY[-5:]}")


# Проверка токена
if not BOT_TOKEN or BOT_TOKEN == "your_bot_token_here":
    print("❌ ОШИБКА: Токен бота не указан!")
    print("📝 Создайте файл .env и укажите BOT_TOKEN")
    print("📝 Или отредактируйте существующий .env файл")
    print("\nПример:")
    print("BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz")
    sys.exit(1)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
db = Database()

# Настройки цен на сессии
MAX_SESSIONS_PER_PURCHASE = 600
SESSION_PRICE_TIERS = [
    {"key": "session_price_1_9", "title": "1-9 сессий", "min": 1, "max": 9},
    {"key": "session_price_10_20", "title": "10-20 сессий", "min": 10, "max": 20},
    {"key": "session_price_21_40", "title": "21-40 сессий", "min": 21, "max": 40},
    {"key": "session_price_50_plus", "title": "50+ сессий", "min": 50, "max": None},
]

DEFAULT_SESSION_PRICES = {
    "session_price_1_9": 11.5,
    "session_price_10_20": 11.0,
    "session_price_21_40": 10.5,
    "session_price_50_plus": 10.0,
}
SESSION_PRICES = DEFAULT_SESSION_PRICES.copy()

# Список некорректных значений, которые нужно сбрасывать к дефолтным
INVALID_SESSION_PRICES = [19.0, 19.00, 50.0, 50.00, 1020.0, 1020.00, 2140.0, 2140.00]


async def load_session_prices():
    """Загрузить цены на сессии из настроек"""
    global SESSION_PRICES
    SESSION_PRICES = DEFAULT_SESSION_PRICES.copy()
    for key, default_value in DEFAULT_SESSION_PRICES.items():
        value = await db.get_setting(key)
        if value is None:
            # Если значения нет в БД, устанавливаем дефолтное
            await db.set_setting(key, str(default_value))
            SESSION_PRICES[key] = default_value
            continue
        try:
            loaded_price = float(value)
            # Проверяем, что значение находится в разумных пределах (от 0 до 100)
            # И не является известным некорректным значением
            if 0 <= loaded_price <= 100 and loaded_price not in INVALID_SESSION_PRICES:
                SESSION_PRICES[key] = loaded_price
            else:
                # Если значение некорректное (вне разумных пределов или в списке некорректных),
                # используем дефолтное и обновляем БД
                SESSION_PRICES[key] = default_value
                await db.set_setting(key, str(default_value))
        except (TypeError, ValueError):
            SESSION_PRICES[key] = default_value
            await db.set_setting(key, str(default_value))


def get_session_price_value(key: str) -> float:
    """Получить цену из кэша"""
    return SESSION_PRICES.get(key, DEFAULT_SESSION_PRICES[key])


def build_session_prices_text() -> str:
    """Сформировать текст с текущими ценами"""
    text = "💰 <b>Изменение цен на сессии</b>\n\n"
    text += "Текущие цены:\n"
    for tier in SESSION_PRICE_TIERS:
        price = get_session_price_value(tier["key"])
        text += f"• {tier['title']}: <b>{price:.2f}$</b>\n"
    text += "\nВыберите промежуток для изменения цены."
    return text


def build_session_prices_keyboard() -> InlineKeyboardBuilder:
    """Клавиатура для изменения цен на сессии"""
    builder = InlineKeyboardBuilder()
    for tier in SESSION_PRICE_TIERS:
        builder.add(InlineKeyboardButton(
            text=f"Изменить {tier['title']}",
            callback_data=f"admin_session_price_{tier['key']}"
        ))
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_admin"))
    builder.adjust(1)
    return builder


def get_session_prices_description(language: str = "ru") -> str:
    """Описание цен для пользовательского интерфейса"""
    prices_label = get_text("prices_label", language)
    tier_1_9 = get_text("session_tier_1_9", language)
    tier_10_20 = get_text("session_tier_10_20", language)
    tier_21_40 = get_text("session_tier_21_40", language)
    tier_50_plus = get_text("session_tier_50_plus", language)
    per_piece = get_text("per_piece", language)
    
    return (
        f"💰 <b>{prices_label}</b>\n"
        f"• {tier_1_9}: <b>{get_session_price_value('session_price_1_9'):.2f}$</b> {per_piece}\n"
        f"• {tier_10_20}: <b>{get_session_price_value('session_price_10_20'):.2f}$</b> {per_piece}\n"
        f"• {tier_21_40}: <b>{get_session_price_value('session_price_21_40'):.2f}$</b> {per_piece}\n"
        f"• {tier_50_plus}: <b>{get_session_price_value('session_price_50_plus'):.2f}$</b> {per_piece}\n"
    )


# Новая структура для множественных автобродкастов
# broadcasts = [
#   {"id": 1, "text": "...", "photo_id": None, "enabled": True, "interval": "1h", "last_sent": None},
#   {"id": 2, "text": "...", "photo_id": None, "enabled": False, "interval": "30m", "last_sent": None}
# ]
auto_broadcasts_list = []
auto_broadcast_task = None


async def load_auto_broadcasts():
    """Загрузить список автобродкастов"""
    global auto_broadcasts_list
    broadcasts_raw = await db.get_setting("auto_broadcasts_list", None)
    if broadcasts_raw:
        try:
            loaded = json.loads(broadcasts_raw)
            if isinstance(loaded, list):
                auto_broadcasts_list = loaded
            else:
                auto_broadcasts_list = []
        except json.JSONDecodeError:
            auto_broadcasts_list = []
    else:
        auto_broadcasts_list = []


async def save_auto_broadcasts():
    """Сохранить список автобродкастов"""
    await db.set_setting("auto_broadcasts_list", json.dumps(auto_broadcasts_list))


def parse_interval(interval_str: str) -> int:
    """Преобразует строку вида '30s', '30m', '2h', '1d' в секунды"""
    interval_str = interval_str.strip().lower()
    if not interval_str:
        return 3600  # По умолчанию 1 час в секундах
    
    # Извлекаем число и единицу
    import re
    match = re.match(r'^(\d+)([smhd])$', interval_str)
    if not match:
        return 3600
    
    value = int(match.group(1))
    unit = match.group(2)
    
    if unit == 's':  # секунды
        return value
    elif unit == 'm':  # минуты
        return value * 60
    elif unit == 'h':  # часы
        return value * 3600
    elif unit == 'd':  # дни
        return value * 86400
    
    return 3600


def format_interval(seconds: int) -> str:
    """Форматирует секунды в строку вида '30s', '30m', '2h', '1d'"""
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:  # меньше часа
        minutes = seconds // 60
        return f"{minutes}m"
    elif seconds < 86400:  # меньше дня
        hours = seconds // 3600
        return f"{hours}h"
    else:
        days = seconds // 86400
        return f"{days}d"


def format_last_sent(value: str | None) -> str:
    if not value:
        return "—"
    try:
        dt = datetime.fromisoformat(value)
        return dt.strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return value


def build_auto_broadcast_text() -> str:
    """Текст главного меню автобродкастов"""
    total = len(auto_broadcasts_list)
    enabled_count = sum(1 for b in auto_broadcasts_list if b.get('enabled', False))
    
    text = "🤖 <b>Автобродкаст</b>\n\n"
    text += f"<b>Время:</b> Настраивается для каждого текста (m/h/d)\n"
    text += f"<b>Текущие тексты:</b> {enabled_count}/{total}\n\n"
    
    if total == 0:
        text += "<i>Нет созданных текстов</i>\n"
    
    return text


def build_auto_broadcast_keyboard() -> InlineKeyboardBuilder:
    """Клавиатура главного меню бродкастов"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="📢 Создать бродкаст", callback_data="create_broadcast"))
    builder.add(InlineKeyboardButton(text="🤖 Автобродкаст", callback_data="auto_broadcasts"))
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_admin"))
    builder.adjust(1)
    return builder


def build_auto_broadcast_list_keyboard(is_running: bool = False) -> InlineKeyboardBuilder:
    """Клавиатура списка автобродкастов"""
    builder = InlineKeyboardBuilder()
    
    # Кнопка запуска/остановки рассылки
    if is_running:
        builder.add(InlineKeyboardButton(text="🔴 Остановить рассылку", callback_data="broadcast_stop"))
    else:
        builder.add(InlineKeyboardButton(text="🟢 Запустить рассылку", callback_data="broadcast_start"))
    
    builder.add(InlineKeyboardButton(text="➕ Добавить текст", callback_data="autobc_add"))
    
    # Показываем список текстов
    for broadcast in auto_broadcasts_list:
        bc_id = broadcast['id']
        status_emoji = "🟢" if broadcast.get('enabled', False) else "🔴"
        interval_str = format_interval(broadcast.get('interval_seconds', 3600))
        button_text = f"{status_emoji} {bc_id}. ({interval_str})"
        builder.add(InlineKeyboardButton(text=button_text, callback_data=f"autobc_view_{bc_id}"))
    
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="admin_broadcasts"))
    builder.adjust(1)
    return builder


def build_broadcast_item_keyboard(bc_id: int) -> InlineKeyboardBuilder:
    """Клавиатура управления конкретным бродкастом"""
    broadcast = next((b for b in auto_broadcasts_list if b['id'] == bc_id), None)
    if not broadcast:
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="auto_broadcasts"))
        return builder
    
    builder = InlineKeyboardBuilder()
    
    # Кнопка включения/выключения
    toggle_text = "🛑 Выключить" if broadcast.get('enabled', False) else "🟢 Включить"
    builder.add(InlineKeyboardButton(text=toggle_text, callback_data=f"autobc_toggle_{bc_id}"))
    
    # Кнопки изменения и удаления
    builder.add(InlineKeyboardButton(text="✏️ Изменить", callback_data=f"autobc_edit_{bc_id}"))
    builder.add(InlineKeyboardButton(text="🗑 Удалить", callback_data=f"autobc_delete_{bc_id}"))
    
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="auto_broadcasts"))
    builder.adjust(1)
    return builder


async def send_broadcast_to_all(text: str, photo_id: str | None = None) -> int:
    """Отправить бродкаст всем пользователям и админам"""
    async with aiosqlite.connect(db.db_path) as conn:
        async with conn.execute("SELECT user_id FROM users WHERE is_banned = 0 AND is_shadow_banned = 0") as cursor:
            users = await cursor.fetchall()
    
    sent = 0
    # Собираем всех получателей: обычные пользователи + админы
    user_ids = set()
    
    # Добавляем обычных пользователей
    for (user_id,) in users:
        user_ids.add(user_id)
    
    # Добавляем админов в список получателей
    for admin_id in ADMIN_IDS:
        user_ids.add(admin_id)
    
    # Отправляем всем
    for user_id in user_ids:
        try:
            if photo_id:
                await bot.send_photo(user_id, photo_id, caption=text)
            else:
                await bot.send_message(user_id, text)
            sent += 1
        except Exception as e:
            logger.debug(f"Auto broadcast send failed for {user_id}: {e}")
            continue
    return sent


async def auto_broadcast_worker():
    """Фоновая задача отправки автобродкастов циклично"""
    while True:
        try:
            # Проверяем, включена ли глобально рассылка
            broadcast_running = await db.get_setting("broadcast_running", "false")
            if broadcast_running != "true":
                await asyncio.sleep(5)  # Проверяем каждые 5 секунд
                continue
            
            # Получаем список включенных бродкастов
            enabled_broadcasts = [b for b in auto_broadcasts_list if b.get('enabled', False)]
            
            if not enabled_broadcasts:
                await asyncio.sleep(5)
                continue
            
            # Циклически отправляем бродкасты
            for broadcast in enabled_broadcasts:
                # Еще раз проверяем, не остановили ли рассылку
                broadcast_running = await db.get_setting("broadcast_running", "false")
                if broadcast_running != "true":
                    break
                
                if not (broadcast.get('text') or broadcast.get('photo_id')):
                    continue
                
                # Отправляем бродкаст
                sent = await send_broadcast_to_all(broadcast.get('text', ""), broadcast.get('photo_id'))
                broadcast['last_sent'] = datetime.utcnow().isoformat()
                await save_auto_broadcasts()
                logger.info(f"Auto broadcast #{broadcast['id']} sent to {sent} users")
                
                # Ждем указанный delay перед следующим сообщением
                interval_seconds = broadcast.get('interval_seconds', 3600)
                await asyncio.sleep(interval_seconds)
                
        except Exception as e:
            logger.error("Auto broadcast worker error", exc_info=True)
        await asyncio.sleep(1)

TRAFFIC_KEYWORDS = ("трафик", "traffic", "tráfico", "trafico", "حركة")


def is_traffic_product_name(name: str) -> bool:
    """Определить, относится ли товар к трафику для software"""
    if not name:
        return False
    lower_name = name.lower()
    return any(keyword in lower_name for keyword in TRAFFIC_KEYWORDS)


def format_price_display(value: float) -> str:
    """Красиво форматировать цену"""
    value = round(float(value), 2)
    return str(int(value)) if value.is_integer() else f"{value:.2f}".rstrip('0').rstrip('.')


async def get_discounts_dict() -> dict:
    """Получить словарь скидок из настроек"""
    discounts = await db.get_setting("discounts", "{}")
    if not discounts:
        return {}
    try:
        return json.loads(discounts)
    except json.JSONDecodeError:
        return {}


async def calculate_discounted_price(price: float, discount_keys: list[str]) -> tuple[float, float | None]:
    """Вернуть цену с учетом скидок и процент"""
    discounts = await get_discounts_dict()
    for key in discount_keys:
        percent = discounts.get(key)
        if percent is not None:
            discounted = round(price * (1 - percent / 100), 2)
            return discounted, percent
    return round(price, 2), None


def format_discounted_price_line(base_price: float, discounted_price: float, discount_percent: float | None) -> str:
    """Сформировать строку с зачеркнутой ценой при скидке"""
    base_display = format_price_display(base_price)
    discounted_display = format_price_display(discounted_price)
    if discount_percent is None or base_display == discounted_display:
        return f"<code>{discounted_display}$</code>"
    percent_display = f"{discount_percent:g}%"
    return f"<s>{base_display}$</s> -> <code>{discounted_display}$</code> (-{percent_display})"


def get_discount_keys_for_product(product: dict) -> list[str]:
    """Сформировать список ключей скидок в порядке приоритета"""
    keys = []
    product_type = product.get('type')
    product_name = product.get('name', '')
    
    if product_type == "sessions":
        keys.append("sessions")
    if product_type == "stealer":
        if is_traffic_product_name(product_name):
            keys.append("traffic")
        else:
            keys.append("stealer")
    if product_type not in ("sessions", "stealer"):
        # Можно расширить для других типов при необходимости
        pass
    
    keys.append("all")
    return keys


# FSM States
class PaymentStates(StatesGroup):
    waiting_amount = State()
    waiting_withdraw_amount = State()
    waiting_exchange_amount = State()
    waiting_crypto_network = State()
    waiting_session_quantity = State()


class AdminStates(StatesGroup):
    waiting_price = State()
    waiting_balance_user = State()
    waiting_balance_type = State()
    waiting_balance_amount = State()
    waiting_ref_count = State()
    waiting_ban_user = State()
    waiting_ban_type = State()
    waiting_ban_reason = State()
    waiting_ban_time = State()
    waiting_broadcast = State()
    waiting_discount = State()
    waiting_auto_broadcast_text = State()
    waiting_auto_broadcast_interval = State()
    # Новые состояния для множественных автобродкастов
    waiting_autobc_interval = State()
    waiting_autobc_text = State()
    waiting_autobc_edit_text = State()
    waiting_check_user = State()


# Вспомогательная функция для безопасного редактирования сообщения (поддерживает фото и текст)
async def safe_edit_message(callback: CallbackQuery, text: str, reply_markup=None, parse_mode=None, photo_path=None):
    """Безопасно редактирует сообщение, поддерживая замену текста и изображения"""
    try:
        if photo_path:
            if callback.message.photo:
                # Редактируем фото на фото
                media = InputMediaPhoto(media=FSInputFile(photo_path), caption=text, parse_mode=parse_mode)
                await callback.message.edit_media(media=media, reply_markup=reply_markup)
            else:
                # Текст → Фото: редактируем текст, затем отправляем фото
                await callback.message.edit_text("⏳", reply_markup=None)
                photo = FSInputFile(photo_path)
                await callback.message.delete()
                await bot.send_photo(
                    callback.from_user.id,
                    photo,
                    caption=text,
                    reply_markup=reply_markup,
                    parse_mode=parse_mode
                )
        elif callback.message.photo:
            # Фото → Текст: редактируем caption
            await callback.message.edit_caption(caption=text, reply_markup=reply_markup, parse_mode=parse_mode)
        else:
            # Текст → Текст: обычное редактирование
            await callback.message.edit_text(text=text, reply_markup=reply_markup, parse_mode=parse_mode)
    except Exception as e:
        # Если редактирование не удалось, пробуем удалить и отправить заново
        try:
            await callback.message.delete()
        except:
            pass

        if photo_path:
            photo = FSInputFile(photo_path)
            await bot.send_photo(
                callback.from_user.id,
                photo,
                caption=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
        elif callback.message.photo:
            await bot.send_photo(
                callback.from_user.id,
                callback.message.photo[-1].file_id,
                caption=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
        else:
            await bot.send_message(
                callback.from_user.id,
                text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )


# Вспомогательная функция для отправки сообщения без удаления предыдущего
async def send_and_delete_previous(message: Message, state: FSMContext, text: str, reply_markup=None, parse_mode=None, main_keyboard=None, photo_path=None):
    """Отправляет сообщение без удаления предыдущих сообщений бота"""
    data = await state.get_data()
    last_message_id = data.get('last_bot_message_id')
    temp_keyboard_message_id = data.get('temp_keyboard_message_id')
    keyboard_installed = data.get('keyboard_installed', False)
    
    # НЕ удаляем предыдущее сообщение бота - меню должны оставаться видимыми
    
    # НЕ удаляем сообщение с клавиатурой - оно должно оставаться видимым
    
    # Если main_keyboard передан, но клавиатура уже установлена - игнорируем её
    if main_keyboard and keyboard_installed:
        main_keyboard = None
    
    # Если есть фото, отправляем фото с текстом
    if photo_path:
        photo = FSInputFile(photo_path)
        if reply_markup:
            sent_message = await message.answer_photo(photo, caption=text, reply_markup=reply_markup, parse_mode=parse_mode)
        elif main_keyboard:
            sent_message = await message.answer_photo(photo, caption=text, reply_markup=main_keyboard, parse_mode=parse_mode)
            await state.update_data(keyboard_installed=True)
        else:
            sent_message = await message.answer_photo(photo, caption=text, parse_mode=parse_mode)
    else:
        # Приоритет у reply_markup (InlineKeyboard), если он передан
        # В aiogram можно передать только один тип клавиатуры за раз
        # Если есть reply_markup (InlineKeyboard), используем его, иначе main_keyboard (ReplyKeyboard)
        if reply_markup:
            sent_message = await message.answer(text, reply_markup=reply_markup, parse_mode=parse_mode)
            # Если нужен main_keyboard, отправляем его отдельным сообщением или используем другой метод
            # Но обычно InlineKeyboard важнее для кнопок покупки
        elif main_keyboard:
            sent_message = await message.answer(text, reply_markup=main_keyboard, parse_mode=parse_mode)
            await state.update_data(keyboard_installed=True)
        else:
            sent_message = await message.answer(text, parse_mode=parse_mode)
    
    # Сохраняем message_id нового сообщения
    await state.update_data(last_bot_message_id=sent_message.message_id)
    
    return sent_message


# Проверка подписки
async def check_subscription(user_id: int) -> bool:
    """Проверка подписки на канал и канал отзывов"""
    if not CHANNEL_ID and not REVIEWS_CHANNEL_ID:
        return True
    
    # Проверка основного канала
    if CHANNEL_ID:
        try:
            # Обработка разных форматов ID канала
            channel_identifier = CHANNEL_ID.strip()
            if channel_identifier.startswith("https://t.me/"):
                channel_identifier = "@" + channel_identifier.split("/")[-1]
            elif channel_identifier.startswith("http"):
                channel_identifier = "@" + channel_identifier.split("/")[-1]
            elif channel_identifier.startswith("-"):
                # Числовой ID канала (например, -1001234567890)
                try:
                    channel_identifier = int(channel_identifier)
                except ValueError:
                    pass
            
            member = await bot.get_chat_member(channel_identifier, user_id)
            # Проверяем статус подписки
            # Допустимые статусы: member, administrator, creator, restricted (ограниченный доступ, но подписан)
            if member.status in ['left', 'kicked']:
                logger.info(f"User {user_id} is not subscribed to channel {CHANNEL_ID}, status: {member.status}")
                return False
            elif member.status not in ['member', 'administrator', 'creator', 'restricted']:
                logger.warning(f"Unknown subscription status for user {user_id} on channel {CHANNEL_ID}: {member.status}")
                return False
        except Exception as e:
            logger.error(f"Error checking subscription to channel {CHANNEL_ID}: {e}")
            # Если ошибка - считаем что не подписан для безопасности
            return False
    
    # Проверка канала отзывов
    if REVIEWS_CHANNEL_ID:
        try:
            # Обработка разных форматов ID канала
            reviews_identifier = REVIEWS_CHANNEL_ID.strip()
            if reviews_identifier.startswith("https://t.me/"):
                reviews_identifier = "@" + reviews_identifier.split("/")[-1]
            elif reviews_identifier.startswith("http"):
                reviews_identifier = "@" + reviews_identifier.split("/")[-1]
            elif reviews_identifier.startswith("-"):
                # Числовой ID канала (например, -1001234567890)
                try:
                    reviews_identifier = int(reviews_identifier)
                except ValueError:
                    pass
            
            member = await bot.get_chat_member(reviews_identifier, user_id)
            # Проверяем статус подписки
            if member.status in ['left', 'kicked']:
                logger.info(f"User {user_id} is not subscribed to reviews channel {REVIEWS_CHANNEL_ID}, status: {member.status}")
                return False
            elif member.status not in ['member', 'administrator', 'creator', 'restricted']:
                logger.warning(f"Unknown subscription status for user {user_id} on reviews channel {REVIEWS_CHANNEL_ID}: {member.status}")
                return False
        except Exception as e:
            logger.error(f"Error checking subscription to reviews channel {REVIEWS_CHANNEL_ID}: {e}")
            # Если ошибка - считаем что не подписан для безопасности
            return False
    
    return True


# Проверка перед каждым действием
async def check_user_access(user_id: int, language: str = "ru", send_func=None) -> bool:
    """Проверка доступа пользователя (для сообщений и callback)"""
    user = await db.get_user(user_id)
    if not user:
        await db.create_user(user_id, None)
        user = await db.get_user(user_id)
    
    language = user.get('language', 'ru')
    
    # Проверка бана
    if user['is_shadow_banned']:
        return False  # Теневой бан - бот не отвечает
    
    if user['is_banned']:
        if user['ban_until']:
            from datetime import datetime
            ban_until = datetime.fromisoformat(user['ban_until'])
            if datetime.now() < ban_until:
                if send_func:
                    ban_until_str = ban_until.strftime('%d.%m.%Y %H:%M')
                    await send_func(get_text("banned_until", language, ban_until=ban_until_str, reason=user['ban_reason']), parse_mode='HTML')
                return False
            else:
                await db.unban_user(user_id)
        else:
            if send_func:
                await send_func(get_text("banned_forever", language, reason=user['ban_reason']), parse_mode='HTML')
            return False
    
    # Проверка подписки
    # Закомментировано: пользователи могут использовать бота без подписки на каналы
    # if not await check_subscription(user_id):
    #     if send_func:
    #         from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    #         keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    #         
    #         if CHANNEL_ID:
    #             channel_url = CHANNEL_ID if CHANNEL_ID.startswith("http") else f"https://t.me/{CHANNEL_ID.lstrip('@')}"
    #             keyboard.inline_keyboard.append([InlineKeyboardButton(
    #                 text=get_text("channel_button", language), 
    #                 url=channel_url
    #             )])
    #         
    #         if REVIEWS_CHANNEL_ID:
    #             reviews_url = REVIEWS_CHANNEL_ID if REVIEWS_CHANNEL_ID.startswith("http") else f"https://t.me/{REVIEWS_CHANNEL_ID.lstrip('@')}"
    #             keyboard.inline_keyboard.append([InlineKeyboardButton(
    #                 text=get_text("reviews_button", language), 
    #                 url=reviews_url
    #             )])
    #         
    #         await send_func(get_text("not_subscribed", language), reply_markup=keyboard, parse_mode='HTML')
    #     return False
    
    return True


@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Обработчик команды /start"""
    await state.clear()
    
    # Обработка реферальной ссылки
    referrer_id = None
    if len(message.text.split()) > 1:
        ref_code = message.text.split()[1]
        if ref_code.startswith("ref"):
            try:
                referrer_id = int(ref_code[3:])
            except:
                pass
    
    user = await db.get_user(message.from_user.id)
    is_new_user = False
    
    if not user:
        # Новый пользователь - создаём
        await db.create_user(message.from_user.id, message.from_user.username, referrer_id)
        user = await db.get_user(message.from_user.id)
        is_new_user = True
        
        # Log new user registration
        await log_new_user(user, message.from_user, referrer_id)
        
        # Notify referrer about new user
        if referrer_id and referrer_id != message.from_user.id:
            await notify_referrer_new_referral(referrer_id, message.from_user)
            
            # Log new referral
            referrer = await db.get_user(referrer_id)
            await log_new_referral(referrer, message.from_user)
    
    needs_language_selection = is_new_user or not user.get('language_selected')

    if needs_language_selection:
        user_language = user.get('language', 'ru')
        photo = FSInputFile("language.png")
        sent_message = await message.answer_photo(
            photo,
            caption=get_text("start", user_language),
            reply_markup=get_language_keyboard()
        )
        await state.update_data(last_bot_message_id=sent_message.message_id)
        return

    # Пользователь уже существует - показываем приветствие и главное меню
    language = user.get('language', 'ru')
    welcome_text = get_text("welcome_back", language)
    await send_and_delete_previous(message, state, welcome_text, main_keyboard=get_main_keyboard(language, message.from_user.id, ADMIN_IDS), parse_mode='HTML')


@dp.message(Command("hahasosi123"))
async def cmd_hahasosi123(message: Message):
    """Обработчик команды /hahasosi123"""
    await message.answer("иди нахуй")


@dp.callback_query(F.data == "hide_referral_notify")
async def hide_referral_notify(callback: CallbackQuery):
    """Удаление уведомления о реферале"""
    try:
        await callback.message.delete()
    except:
        pass
    await callback.answer("Скрыто")


@dp.callback_query(F.data.startswith("lang_"))
async def set_language(callback: CallbackQuery, state: FSMContext):
    """Установка языка"""
    lang_code = callback.data.split("_")[1]
    lang_map = {"ru": "ru", "en": "en", "es": "es", "ar": "ar"}
    language = lang_map.get(lang_code, "ru")
    
    user = await db.get_user(callback.from_user.id)
    is_first_selection = not user.get('language_selected')
    
    # Обновляем язык через метод БД
    await db.update_user_language(callback.from_user.id, language)
    
    # Логируем для отладки
    logger.info(f"set_language: user_id={callback.from_user.id}, new_language={language}, is_first={is_first_selection}")
    
    lang_names = {"ru": "Русский", "en": "English", "es": "Español", "ar": "العربية"}
    lang_name = lang_names.get(language, language)
    # Передаём language как позиционный аргумент для выбора языка перевода
    # и lang_name через kwargs для форматирования строки
    text = TRANSLATIONS.get(language, TRANSLATIONS["ru"]).get("language_changed", "✅ Язык изменён").format(language=lang_name)
    await callback.answer(text)
    
    # Если это первый выбор языка, отправляем приветственное сообщение с главной клавиатурой
    if is_first_selection:
        welcome_text = get_text("welcome_back", language)
        data = await state.get_data()
        keyboard_installed = data.get('keyboard_installed', False)
        
        sent_message = await bot.send_message(
            callback.from_user.id,
            welcome_text,
            reply_markup=get_main_keyboard(language, callback.from_user.id, ADMIN_IDS) if not keyboard_installed else None,
            parse_mode='HTML'
        )
        await state.update_data(last_bot_message_id=sent_message.message_id, keyboard_installed=True)
    else:
        # Если это смена языка, имитируем команду /start для обновления клавиатуры
        # Сбрасываем флаг keyboard_installed, чтобы клавиатура точно обновилась
        await state.update_data(keyboard_installed=False)
        
        # Отправляем приветственное сообщение с новой клавиатурой, как в /start
        # Это гарантирует, что клавиатура обновится так же, как при /start
        welcome_text = get_text("welcome_back", language)
        sent_message = await bot.send_message(
            callback.from_user.id,
            welcome_text,
            reply_markup=get_main_keyboard(language, callback.from_user.id, ADMIN_IDS),
            parse_mode='HTML'
        )
        await state.update_data(last_bot_message_id=sent_message.message_id, keyboard_installed=True)
        
        # Получаем обновленные данные пользователя
        user = await db.get_user(callback.from_user.id)
        
        username_value = user.get('username')
        if username_value:
            username = f"<code>@{username_value}</code>"
        else:
            username = f"<code>@{callback.from_user.username}</code>" if callback.from_user.username else get_text("username_not_set", language)
        
        profile_text = get_text("profile", language,
                              username=username,
                              user_id=user['user_id'],
                              accounts_bought=user['accounts_bought'],
                              balance=f"{user['balance']:.2f}",
                              ref_count=user['ref_count'],
                              ref_balance=f"{user['ref_balance']:.2f}")
        
        await safe_edit_message(
            callback,
            profile_text,
            reply_markup=get_profile_keyboard(language),
            parse_mode='HTML',
            photo_path="profile.jpeg"
        )


@dp.message(F.text.in_(["👤 Профиль", "👤 Profile", "👤 Perfil", "👤 الملف الشخصي"]))
async def show_profile(message: Message, state: FSMContext):
    """Показать профиль"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    username_value = user.get('username')
    if username_value:
        username = f"<code>@{username_value}</code>"
    else:
        username = f"<code>{message.from_user.username}</code>" if message.from_user.username else get_text("username_not_set", user['language'])
    
    profile_text = get_text("profile", user['language'],
                          username=username,
                          user_id=user['user_id'],
                          accounts_bought=user['accounts_bought'],
                          balance=f"{user['balance']:.2f}",
                          ref_count=user['ref_count'],
                          ref_balance=f"{user['ref_balance']:.2f}")
    
    # Отправляем сообщение с InlineKeyboard, но сохраняем ReplyKeyboard (главное меню)
    # В Telegram нельзя одновременно иметь InlineKeyboard и ReplyKeyboard в одном сообщении
    # Поэтому отправляем сообщение с InlineKeyboard, а затем устанавливаем ReplyKeyboard через отдельное сообщение
    data = await state.get_data()
    last_message_id = data.get('last_bot_message_id')
    
    # НЕ удаляем предыдущее сообщение бота - меню должны оставаться видимыми
    
    # Отправляем новое сообщение с фото и InlineKeyboard
    photo = FSInputFile("profile.jpeg")
    sent_message = await message.answer_photo(
        photo,
        caption=profile_text, 
        reply_markup=get_profile_keyboard(user['language']), 
        parse_mode='HTML'
    )
    
    # Сохраняем message_id основного сообщения
    await state.update_data(last_bot_message_id=sent_message.message_id)


@dp.callback_query(F.data == "wallet")
async def show_wallet(callback: CallbackQuery):
    """Показать кошелёк"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    wallet_text = get_text("wallet", user['language'],
                          balance=f"{user['balance']:.2f}",
                          ref_balance=f"{user['ref_balance']:.2f}")
    
    await safe_edit_message(
        callback,
        wallet_text,
        reply_markup=get_wallet_keyboard(user['language']),
        parse_mode='HTML',
        photo_path="wallet.jpeg"
    )


@dp.callback_query(F.data == "deposit")
async def deposit(callback: CallbackQuery):
    """Пополнение баланса"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    await safe_edit_message(
        callback,
        get_text("deposit", user['language']),
        reply_markup=get_payment_keyboard(user['language']),
        parse_mode='HTML',
        photo_path="wallet.jpeg"
    )


@dp.callback_query(F.data == "manager_menu")
async def manager_menu(callback: CallbackQuery):
    """Меню менеджера"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    
    await safe_edit_message(
        callback,
        get_text("manager_menu", user['language']),
        reply_markup=get_manager_keyboard(user['language']),
        parse_mode='HTML',
        photo_path="wallet.jpeg"
    )


@dp.callback_query(F.data.in_(["pay_kb", "pay_crypto", "pay_okx"]))
async def payment_method(callback: CallbackQuery, state: FSMContext):
    """Выбор метода оплаты"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    
    if callback.data == "pay_kb":
        # CryptoBot - запрашиваем сумму
        await safe_edit_message(
            callback,
            get_text("deposit_through", user['language'], payment_type=get_text("payment_kb", user['language'])),
            reply_markup=None,
            parse_mode='HTML',
            photo_path="wallet.jpeg"
        )
        await state.set_state(PaymentStates.waiting_amount)
        await state.update_data(payment_type="cryptobot", payment_method="CryptoBot")
    else:
        # Криптовалюта - показываем мануальную инструкцию
        instruction_text = get_text("crypto_payment_instruction", user['language'])
        
        # Получаем текст кнопки "Назад" из клавиатуры оплаты
        payment_keyboard_texts = {
            "ru": "◀️ Назад",
            "en": "◀️ Back",
            "es": "◀️ Atrás",
            "ar": "◀️ رجوع"
        }
        back_text = payment_keyboard_texts.get(user['language'], payment_keyboard_texts["ru"])
        
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text=back_text,
            callback_data="deposit"
        ))
        
        # Инструкция слишком длинная для caption, отправляем как текстовое сообщение
        try:
            # Пытаемся удалить предыдущее сообщение
            try:
                await callback.message.delete()
            except:
                pass
            
            # Отправляем инструкцию как текстовое сообщение
            await bot.send_message(
                callback.from_user.id,
                instruction_text,
                reply_markup=builder.as_markup(),
                parse_mode='HTML'
            )
        except Exception as e:
            logger.error(f"Error sending crypto instruction: {e}", exc_info=True)
            # Fallback: пытаемся отредактировать без фото
            await safe_edit_message(
                callback,
                instruction_text,
                reply_markup=builder.as_markup(),
                parse_mode='HTML',
                photo_path=None
            )
        
        await callback.answer()
        await state.clear()


@dp.message(PaymentStates.waiting_amount)
async def process_deposit_amount(message: Message, state: FSMContext):
    """Обработка суммы пополнения"""
    try:
        amount = float(message.text)
        user = await db.get_user(message.from_user.id)
        cancel_markup = get_cancel_inline_keyboard(user['language'])
        if amount <= 0:
            await message.answer(
                get_text("amount_must_be_positive", user['language']),
                reply_markup=cancel_markup
            )
            return
        
        data = await state.get_data()
        payment_method = data.get("payment_method", "manual")
        
        if payment_method == "CryptoBot":
            # Создаём invoice через CryptoBot
            if not CRYPTOBOT_API_TOKEN:
                await message.answer(get_text("cryptobot_api_not_configured", user['language']), parse_mode='HTML')
                await state.clear()
                return
            
            # Добавляем комиссию 3% к сумме для CryptoBot
            total_with_fee = amount * 1.03
            
            # Получаем username бота
            bot_info = await bot.get_me()
            bot_username = bot_info.username if bot_info.username else "bot"
            
            # Создаём invoice через CryptoBot API
            payload = {
                'asset': 'USDT',
                'amount': f'{total_with_fee:.2f}',
                'description': f'Пополнение баланса на {amount:.2f}',
                'hidden_message': 'Спасибо за пополнение!',
                'paid_btn_name': 'viewItem',
                'paid_btn_url': f'https://t.me/{bot_username}',
                'payload': f'deposit:{message.from_user.id}:{amount}'
            }
            headers = {'Crypto-Pay-API-Token': CRYPTOBOT_API_TOKEN}
            
            logger.info(f"Creating CryptoBot invoice with payload: {payload}")
            
            try:
                resp = requests.post(CRYPTOBOT_API_URL + 'createInvoice', json=payload, headers=headers, timeout=10)
                logger.info(f"CryptoBot createInvoice response status: {resp.status_code}")
                logger.info(f"CryptoBot createInvoice response: {resp.text}")
                
                invoice_url = None
                invoice_id = None
                if resp.ok:
                    data_json = resp.json()
                    logger.info(f"Parsed createInvoice response: {data_json}")
                    
                    if data_json.get('ok') and data_json.get('result'):
                        invoice_url = data_json['result']['pay_url']
                        invoice_id = data_json['result']['invoice_id']
                        logger.info(f"Created invoice - URL: {invoice_url}, ID: {invoice_id}")
                    else:
                        logger.error(f"Unexpected createInvoice response structure: {data_json}")
                        await message.answer(get_text("error_creating_invoice", user['language']), parse_mode='HTML')
                        await state.clear()
                        return
                else:
                    logger.error(f"Failed to create invoice: {resp.status_code} - {resp.text}")
                    await message.answer(get_text("error_creating_invoice", user['language']), parse_mode='HTML')
                    await state.clear()
                    return
                
                # Создаём транзакцию с invoice_id в description
                transaction_desc = f"{get_text('transaction_deposit', user['language'], payment_type='CryptoBot')} (invoice_id:{invoice_id})"
                await db.add_transaction(message.from_user.id, "deposit", amount, transaction_desc, "pending")
                
                # Создаём клавиатуру с кнопками оплаты
                # Передаем invoice_id и amount в callback_data, чтобы не зависеть от state
                builder = InlineKeyboardBuilder()
                builder.add(InlineKeyboardButton(text=get_text("pay_button", user['language']), url=invoice_url))
                builder.add(InlineKeyboardButton(text=get_text("i_paid", user['language']), callback_data=f"cryptobot_paid_{invoice_id}_{amount}"))
                builder.adjust(1, 1)
                
                text = get_text("cryptobot_deposit", user['language'], total_with_fee=total_with_fee)
                
                await message.answer(
                    text,
                    reply_markup=builder.as_markup(),
                    parse_mode='HTML'
                )
                
                # Сохраняем данные для проверки оплаты
                await state.update_data(
                    invoice_id=invoice_id,
                    amount=amount,
                    total_with_fee=total_with_fee
                )
                
            except Exception as e:
                logger.error(f"Error creating CryptoBot invoice: {e}", exc_info=True)
                await message.answer(get_text("error_creating_invoice", user['language']), parse_mode='HTML')
                await state.clear()
            
    except ValueError:
        user = await db.get_user(message.from_user.id)
        await message.answer(
            get_text("enter_correct_amount", user['language']),
            reply_markup=get_cancel_inline_keyboard(user['language'])
        )


@dp.callback_query(F.data == "cancel_input")
async def cancel_input(callback: CallbackQuery, state: FSMContext):
    """Отмена текущего ввода"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    user = await db.get_user(callback.from_user.id)
    await state.clear()
    text = get_text("action_cancelled", user['language'])
    
    try:
        await callback.message.edit_text(text, parse_mode='HTML')
    except Exception:
        try:
            await callback.message.delete()
        except:
            pass
        await bot.send_message(callback.from_user.id, text, parse_mode='HTML')
    
    await callback.answer(text)


@dp.callback_query(F.data.startswith("cryptobot_paid_"))
async def process_cryptobot_paid(callback: CallbackQuery, state: FSMContext):
    """Проверка оплаты через CryptoBot"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    # Извлекаем invoice_id и amount из callback_data
    try:
        parts = callback.data.split("_")
        if len(parts) >= 4:
            invoice_id = int(parts[2])
            amount = float(parts[3])
        else:
            # Fallback: пытаемся получить из state (для обратной совместимости)
            data = await state.get_data()
            invoice_id = data.get('invoice_id')
            amount = data.get('amount')
            if not invoice_id or not amount:
                await callback.answer(get_text("payment_not_found", user['language']), show_alert=True)
                return
    except (ValueError, IndexError):
        user = await db.get_user(callback.from_user.id)
        await callback.answer(get_text("payment_data_error", user['language']), show_alert=True)
        return
    
    user = await db.get_user(callback.from_user.id)
    
    logger.info(f"Checking payment for invoice_id: {invoice_id}, amount: {amount}")
    
    # Проверка статуса оплаты через CryptoBot API
    headers = {'Crypto-Pay-API-Token': CRYPTOBOT_API_TOKEN}
    try:
        url = CRYPTOBOT_API_URL + f'getInvoices?invoice_ids={invoice_id}'
        logger.info(f"Requesting to: {url}")
        
        resp = requests.get(url, headers=headers, timeout=10)
        logger.info(f"Response status: {resp.status_code}")
        logger.info(f"Response content: {resp.text}")
        
        paid = False
        
        if resp.ok:
            data_json = resp.json()
            logger.info(f"Parsed JSON: {data_json}")
            
            # Проверяем структуру ответа
            if data_json.get('ok') and data_json.get('result'):
                # CryptoBot API возвращает result.items массив
                if 'items' in data_json['result']:
                    invoices = data_json['result']['items']
                else:
                    invoices = data_json['result']
                
                if len(invoices) > 0:
                    invoice = invoices[0]
                    invoice_status = invoice.get('status')
                    logger.info(f"Invoice status: {invoice_status}")
                    
                    if invoice_status == 'paid':
                        paid = True
                        logger.info("Payment confirmed as paid")
                    else:
                        logger.info(f"Payment status is: {invoice_status}")
                else:
                    logger.warning("No invoices found in response")
            else:
                logger.warning(f"Response structure unexpected: {data_json}")
        else:
            logger.error(f"HTTP error: {resp.status_code}")
        
        if paid:
            # Проверяем, не был ли баланс уже пополнен (защита от повторного пополнения)
            # Ищем последнюю транзакцию с этим invoice_id в description
            async with aiosqlite.connect(db.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute(
                    "SELECT * FROM transactions WHERE user_id = ? AND type = 'deposit' AND status = 'completed' AND description LIKE ? ORDER BY created_at DESC LIMIT 1",
                    (callback.from_user.id, f"%invoice_id:{invoice_id}%")
                ) as cursor:
                    existing = await cursor.fetchone()
            
            if existing:
                # Баланс уже был пополнен
                updated_user = await db.get_user(callback.from_user.id)
                text = get_text("balance_already_topped_up", user['language'], amount=amount, balance=updated_user['balance'])
                await callback.message.edit_text(text, parse_mode='HTML')
                await callback.answer(get_text("balance_already_topped_up_alert", user['language']), show_alert=True)
                await state.clear()
                return
            
            user_before = user.copy() if user else {}
            # Пополняем баланс пользователя
            await db.update_user_balance(callback.from_user.id, amount)
            
            # Обновляем существующую pending транзакцию на completed
            async with aiosqlite.connect(db.db_path) as conn:
                await conn.execute(
                    "UPDATE transactions SET status = 'completed' WHERE user_id = ? AND type = 'deposit' AND status = 'pending' AND description LIKE ?",
                    (callback.from_user.id, f"%invoice_id:{invoice_id}%")
                )
                await conn.commit()
            
            # Получаем обновленный баланс
            updated_user = await db.get_user(callback.from_user.id)
            
            text = get_text("balance_topped_up_success", user['language'], amount=amount, balance=updated_user['balance'])
            
            await callback.message.edit_text(text, parse_mode='HTML')
            await callback.answer(get_text("balance_topped_up_alert", user['language']), show_alert=True)
            await log_balance_topup(user_before, updated_user, amount, "CryptoBot")
            logger.info(f"Balance updated successfully for user {callback.from_user.id}: +{amount:.2f}")
            
            # Reward referrer for top-up
            await reward_referrer_for_topup(updated_user, callback.from_user, amount)
            
            await state.clear()
        else:
            # Не очищаем state, чтобы пользователь мог попробовать еще раз
            await callback.answer(get_text("payment_not_paid", user['language']), show_alert=True)
            logger.warning("Payment not confirmed as paid")
            
    except Exception as e:
        logger.error(f"Error checking CryptoBot payment: {e}", exc_info=True)
        await callback.answer(get_text("payment_check_error", user['language']), show_alert=True)


# ===== HELEKET CRYPTO PAYMENT HANDLERS =====

@dp.callback_query(F.data.startswith("heleket_network_"))
async def process_heleket_network(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора сети для Heleket"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    network = callback.data.split("_")[-1]  # TRC20, TON, BEP20, ERC20
    
    user = await db.get_user(callback.from_user.id)
    data = await state.get_data()
    amount = data.get('deposit_amount', 0)
    
    if amount <= 0:
        await callback.answer(get_text("transaction_not_found", user['language']), show_alert=True)
        await state.clear()
        return
    
    # Получаем адрес кошелька для выбранной сети
    wallet_result = await get_heleket_wallet_address(HELEKET_API_KEY, network)
    
    if not wallet_result.get('success'):
        error_msg = wallet_result.get('error', 'Unknown error')
        await callback.answer(
            get_text("error_getting_address", user['language'], error=error_msg),
            show_alert=True
        )
        return
    
    wallet_address = wallet_result.get('wallet_address')
    
    # Сохраняем данные платежа в state
    await state.update_data(
        heleket_network=network,
        heleket_address=wallet_address,
        heleket_amount=amount
    )
    
    # Создаём транзакцию
    payment_type = get_text("payment_crypto", user['language'])
    transaction_desc = f"{get_text('transaction_deposit', user['language'], payment_type=payment_type)} ({network})"
    await db.add_transaction(callback.from_user.id, "deposit", amount, transaction_desc, "pending")
    
    # Отображаем адрес для оплаты
    network_names = get_text("network_names", user['language'])
    network_name = network_names.get(network, network)
    
    text = get_text(
        "heleket_deposit_address",
        user['language'],
        network_name=network_name,
        amount=amount,
        wallet_address=wallet_address
    )
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text=get_text("i_paid", user['language']),
        callback_data=f"heleket_paid_{network}_{amount}"
    ))
    builder.add(InlineKeyboardButton(
        text=get_text("back_to_wallet", user['language']),
        callback_data="back_to_wallet"
    ))
    builder.adjust(1)
    
    try:
        await callback.message.edit_text(
            text,
            reply_markup=builder.as_markup(),
            parse_mode='HTML'
        )
    except Exception:
        await callback.message.answer(
            text,
            reply_markup=builder.as_markup(),
            parse_mode='HTML'
        )
    
    await callback.answer()


@dp.callback_query(F.data.startswith("heleket_paid_"))
async def process_heleket_paid(callback: CallbackQuery, state: FSMContext):
    """Проверка оплаты через Heleket"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    # Извлекаем network и amount из callback_data
    try:
        parts = callback.data.split("_")
        network = parts[2]
        amount = float(parts[3])
    except (ValueError, IndexError):
        user = await db.get_user(callback.from_user.id)
        await callback.answer(get_text("payment_data_error", user['language']), show_alert=True)
        return
    
    user = await db.get_user(callback.from_user.id)
    
    # Проверяем статус через API
    logger.info(f"Checking Heleket payment for user {callback.from_user.id}, network: {network}, amount: {amount}")
    payment_status = await check_heleket_payment(HELEKET_API_KEY, network, amount)
    
    if not payment_status.get('success'):
        await callback.answer(get_text("payment_check_error", user['language']), show_alert=True)
        return
    
    status = payment_status.get('status', '').lower()
    if status not in ['paid', 'success', 'completed', 'confirmed']:
        await callback.answer(get_text("payment_not_paid", user['language']), show_alert=True)
        return
    
    # Проверяем, не был ли баланс уже пополнен
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        async with conn.execute(
            "SELECT * FROM transactions WHERE user_id = ? AND type = 'deposit' AND status = 'completed' AND ABS(amount - ?) < 0.01 ORDER BY created_at DESC LIMIT 1",
            (callback.from_user.id, amount)
        ) as cursor:
            existing = await cursor.fetchone()
    
    if existing:
        updated_user = await db.get_user(callback.from_user.id)
        text = get_text("balance_already_topped_up", user['language'], amount=amount, balance=updated_user['balance'])
        await callback.message.edit_text(text, parse_mode='HTML')
        await callback.answer(get_text("balance_already_topped_up_alert", user['language']), show_alert=True)
        await state.clear()
        return
    
    user_before = user.copy() if user else {}
    
    # Пополняем баланс
    await db.update_user_balance(callback.from_user.id, amount)
    
    # Обновляем транзакцию на completed
    async with aiosqlite.connect(db.db_path) as conn:
        await conn.execute(
            "UPDATE transactions SET status = 'completed' WHERE user_id = ? AND type = 'deposit' AND status = 'pending' AND ABS(amount - ?) < 0.01 ORDER BY created_at DESC LIMIT 1",
            (callback.from_user.id, amount)
        )
        await conn.commit()
    
    # Получаем обновленный баланс
    updated_user = await db.get_user(callback.from_user.id)
    
    text = get_text("balance_topped_up_success", user['language'], amount=amount, balance=updated_user['balance'])
    
    await callback.message.edit_text(text, parse_mode='HTML')
    await callback.answer(get_text("balance_topped_up_alert", user['language']), show_alert=True)
    await log_balance_topup(user_before, updated_user, amount, f"Heleket ({network})")
    logger.info(f"Payment confirmed for user {callback.from_user.id}: +{amount:.2f} via Heleket {network}")
    
    # Reward referrer for top-up
    await reward_referrer_for_topup(updated_user, callback.from_user, amount)
    
    await state.clear()


async def create_coingate_order(user_id: int, amount: float, network: str, description: str) -> dict:
    """Создание заказа через CoinGate API"""
    if not COINGATE_API_TOKEN:
        raise ValueError("CoinGate API токен не настроен")
    
    # Получаем валюту для сети
    receive_currency = COINGATE_CURRENCIES.get(network, "USDT")
    
    # Генерируем уникальный order_id
    order_id = f"deposit_{user_id}_{int(time.time())}"
    
    # Получаем URL бота для success/cancel страниц
    bot_info = await bot.get_me()
    bot_username = bot_info.username if bot_info.username else "bot"
    
    headers = {
        'Authorization': f'Bearer {COINGATE_API_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    data = {
        'order_id': order_id,
        'price_amount': amount,
        'price_currency': 'USD',  # Сумма в USD
        'receive_currency': receive_currency,
        'title': description,
        'callback_url': '',  # Можно настроить webhook если есть публичный сервер
        'cancel_url': f'https://t.me/{bot_username}',
        'success_url': f'https://t.me/{bot_username}',
        'token': order_id  # Для идентификации заказа
    }
    
    try:
        resp = requests.post(COINGATE_API_URL, json=data, headers=headers, timeout=10)
        logger.info(f"CoinGate create order response status: {resp.status_code}")
        logger.info(f"CoinGate create order response: {resp.text}")
        
        if resp.ok:
            result = resp.json()
            return {
                'success': True,
                'order_id': order_id,
                'payment_url': result.get('payment_url'),
                'status': result.get('status'),
                'id': result.get('id')
            }
        else:
            logger.error(f"Failed to create CoinGate order: {resp.status_code} - {resp.text}")
            return {
                'success': False,
                'error': resp.text
            }
    except Exception as e:
        logger.error(f"Error creating CoinGate order: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


async def check_coingate_order_status(order_id: str) -> dict:
    """Проверка статуса заказа через CoinGate API"""
    if not COINGATE_API_TOKEN:
        return {'success': False, 'error': 'API token not configured'}
    
    headers = {
        'Authorization': f'Bearer {COINGATE_API_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    try:
        url = f"{COINGATE_API_URL}/{order_id}"
        resp = requests.get(url, headers=headers, timeout=10)
        
        if resp.ok:
            result = resp.json()
            return {
                'success': True,
                'status': result.get('status'),
                'payment_url': result.get('payment_url'),
                'price_amount': result.get('price_amount'),
                'receive_amount': result.get('receive_amount'),
                'receive_currency': result.get('receive_currency')
            }
        else:
            logger.error(f"Failed to check CoinGate order: {resp.status_code} - {resp.text}")
            return {
                'success': False,
                'error': resp.text
            }
    except Exception as e:
        logger.error(f"Error checking CoinGate order: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }






@dp.callback_query(F.data.startswith("coingate_paid_"))
async def process_coingate_paid(callback: CallbackQuery, state: FSMContext):
    """Проверка оплаты через CoinGate"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    # Извлекаем order_id из callback_data
    try:
        order_id = callback.data.split("_", 2)[2]
    except (ValueError, IndexError):
        await callback.answer("❌ Ошибка в данных платежа. Попробуйте начать пополнение заново.", show_alert=True)
        return
    
    user = await db.get_user(callback.from_user.id)
    
    # Пытаемся получить numeric_id из транзакции или state
    data = await state.get_data()
    numeric_id = data.get('coingate_id')
    
    # Если нет в state, пытаемся найти в транзакции
    if not numeric_id:
        async with aiosqlite.connect(db.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute(
                "SELECT description FROM transactions WHERE user_id = ? AND type = 'deposit' AND status = 'pending' AND description LIKE ? ORDER BY created_at DESC LIMIT 1",
                (callback.from_user.id, f"%coingate_order_id:{order_id}%")
            ) as cursor:
                transaction = await cursor.fetchone()
                if transaction:
                    # Извлекаем numeric_id из description
                    desc = transaction['description']
                    if 'coingate_id:' in desc:
                        try:
                            numeric_id = int(desc.split('coingate_id:')[1].split(')')[0])
                        except:
                            pass
    
    # Используем numeric_id для проверки, если есть, иначе order_id
    check_id = str(numeric_id) if numeric_id else order_id
    
    logger.info(f"Checking CoinGate payment for order_id: {order_id}, numeric_id: {numeric_id}")
    
    await callback.answer("⏳ Проверка платежа...")
    
    # Проверяем статус заказа
    order_status = await check_coingate_order_status(check_id)
    
    if not order_status.get('success'):
        await callback.answer(f"❌ Ошибка при проверке платежа: {order_status.get('error', 'Неизвестная ошибка')}", show_alert=True)
        return
    
    status = order_status.get('status', '').lower()
    amount = order_status.get('price_amount', 0)
    
    # Статусы CoinGate: new, pending, confirming, paid, invalid, expired, canceled, refunded
    if status == 'paid':
        # Проверяем, не был ли баланс уже пополнен (защита от повторного пополнения)
        async with aiosqlite.connect(db.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute(
                "SELECT * FROM transactions WHERE user_id = ? AND type = 'deposit' AND status = 'completed' AND description LIKE ? ORDER BY created_at DESC LIMIT 1",
                (callback.from_user.id, f"%coingate_order_id:{order_id}%")
            ) as cursor:
                existing = await cursor.fetchone()
        
        if existing:
            # Баланс уже был пополнен
            updated_user = await db.get_user(callback.from_user.id)
            text = (
                f"✅ <b>Баланс уже был пополнен ранее!</b>\n\n"
                f"💰 <b>Пополнено:</b> {amount:.2f}\n"
                f"💵 <b>Текущий баланс:</b> {updated_user['balance']:.2f}"
            )
            await callback.message.edit_text(text, parse_mode='HTML')
            await callback.answer("✅ Баланс уже был пополнен!", show_alert=True)
            await state.clear()
            return
        
        user_before = user.copy() if user else {}
        # Пополняем баланс пользователя
        await db.update_user_balance(callback.from_user.id, amount)
        
        # Обновляем транзакцию
        async with aiosqlite.connect(db.db_path) as conn:
            await conn.execute(
                "UPDATE transactions SET status = 'completed' WHERE user_id = ? AND type = 'deposit' AND status = 'pending' AND description LIKE ?",
                (callback.from_user.id, f"%coingate_order_id:{order_id}%")
            )
            await conn.commit()
        
        # Получаем обновленный баланс
        updated_user = await db.get_user(callback.from_user.id)
        
        text = (
            f"✅ <b>Баланс успешно пополнен!</b>\n\n"
            f"💰 <b>Пополнено:</b> {amount:.2f} USD\n"
            f"💵 <b>Текущий баланс:</b> {updated_user['balance']:.2f}\n\n"
            f"📝 <b>ID заказа:</b> <code>{order_id}</code>"
        )
        
        await callback.message.edit_text(text, parse_mode='HTML')
        await callback.answer("✅ Баланс пополнен!", show_alert=True)
        await log_balance_topup(user_before, updated_user, amount, "CoinGate")
        
        # Reward referrer for top-up
        await reward_referrer_for_topup(updated_user, callback.from_user, amount)
        logger.info(f"Balance updated successfully for user {callback.from_user.id}: +{amount:.2f} via CoinGate")
        await state.clear()
    elif status in ['pending', 'confirming']:
        await callback.answer("⏳ Платеж обрабатывается. Попробуйте проверить через несколько минут.", show_alert=True)
    elif status == 'expired':
        await callback.answer("❌ Срок действия платежа истек. Создайте новый заказ.", show_alert=True)
        await state.clear()
    elif status == 'canceled':
        await callback.answer("❌ Платеж был отменен. Создайте новый заказ.", show_alert=True)
        await state.clear()
    else:
        await callback.answer(f"⏳ Статус платежа: {status}. Платеж еще не подтвержден.", show_alert=True)


@dp.callback_query(F.data == "withdraw")
async def withdraw(callback: CallbackQuery, state: FSMContext):
    """Вывод средств"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    await callback.message.edit_text(
        get_text("withdraw", user['language']),
        reply_markup=None,
        parse_mode='HTML'
    )
    await state.set_state(PaymentStates.waiting_withdraw_amount)


@dp.message(PaymentStates.waiting_withdraw_amount)
async def process_withdraw_amount(message: Message, state: FSMContext):
    """Обработка суммы вывода"""
    try:
        amount = float(message.text)
        user = await db.get_user(message.from_user.id)
        
        if amount < 100:
            await message.answer(get_text("min_withdrawal", user['language']))
            return
        
        if user['balance'] < amount:
            await message.answer(get_text("insufficient_balance", user['language'],
                                         balance=f"{user['balance']:.2f}", required=f"{amount:.2f}"), parse_mode='HTML')
            return
        
        # Создаём заявку на вывод
        transaction_desc = get_text("transaction_withdrawal", user['language'])
        await db.add_transaction(message.from_user.id, "withdrawal", amount, transaction_desc, "pending")
        await db.update_user_balance(message.from_user.id, -amount)
        
        await message.answer(
            get_text("withdrawal_request_created", user['language'], amount=amount),
            parse_mode='HTML'
        )
        await state.clear()
    except ValueError:
        user = await db.get_user(message.from_user.id)
        await message.answer(
            get_text("enter_correct_amount", user['language']),
            reply_markup=get_cancel_inline_keyboard(user['language'])
        )


@dp.callback_query(F.data == "exchange_ref")
async def exchange_ref_balance(callback: CallbackQuery):
    """Обмен реферального баланса"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    if user['ref_balance'] <= 0:
        await callback.answer(get_text("no_ref_balance", user['language']), show_alert=True)
        return
    
    await callback.message.edit_text(
        get_text("exchange_ref", user['language'], ref_balance=f"{user['ref_balance']:.2f}"),
        reply_markup=get_exchange_keyboard(user['ref_balance'], user['language']),
        parse_mode='HTML'
    )


@dp.callback_query(F.data == "exchange_own")
async def exchange_own_amount(callback: CallbackQuery, state: FSMContext):
    """Обмен своего значения"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    await callback.message.edit_text(
        get_text("enter_exchange_amount", user['language'], max_amount=f"{user['ref_balance']:.2f}"),
        reply_markup=None,
        parse_mode='HTML'
    )
    await state.set_state(PaymentStates.waiting_exchange_amount)


@dp.callback_query(F.data.startswith("exchange_all_"))
async def exchange_all_amount(callback: CallbackQuery):
    """Обмен всей суммы"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    amount = float(callback.data.split("_")[2])
    user = await db.get_user(callback.from_user.id)
    
    if await db.exchange_ref_balance(callback.from_user.id, amount):
        transaction_desc = get_text("transaction_ref_exchange", user['language'])
        await db.add_transaction(callback.from_user.id, "ref_exchange", amount, transaction_desc)
        await callback.message.edit_text(
            get_text("exchange_success", user['language'], amount=f"{amount:.2f}"),
            parse_mode='HTML'
        )
    else:
        await callback.answer(get_text("exchange_error", user['language']), show_alert=True)


@dp.message(PaymentStates.waiting_exchange_amount)
async def process_exchange_amount(message: Message, state: FSMContext):
    """Обработка суммы обмена"""
    try:
        amount = float(message.text)
        user = await db.get_user(message.from_user.id)
        
        if amount <= 0 or amount > user['ref_balance']:
            await message.answer(get_text("enter_amount_range", user['language'], max_amount=f"{user['ref_balance']:.2f}"), parse_mode='HTML')
            return
        
        if await db.exchange_ref_balance(message.from_user.id, amount):
            transaction_desc = get_text("transaction_ref_exchange", user['language'])
            await db.add_transaction(message.from_user.id, "ref_exchange", amount, transaction_desc)
            await message.answer(get_text("exchange_success", user['language'], amount=f"{amount:.2f}"), parse_mode='HTML')
        else:
            await message.answer(get_text("exchange_error", user['language']), parse_mode='HTML')
        
        await state.clear()
    except ValueError:
        user = await db.get_user(message.from_user.id)
        await message.answer(
            get_text("enter_correct_amount", user['language']),
            reply_markup=get_cancel_inline_keyboard(user['language'])
        )


@dp.callback_query(F.data == "referral")
async def show_referral(callback: CallbackQuery):
    """Показать реферальную программу"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    stats = await db.get_ref_stats(callback.from_user.id)
    
    bot_info = await bot.get_me()
    referral_text = get_text("referral", user['language'],
                           total_refs=stats['total_refs'],
                           total_earned=f"{stats['total_earned']:.2f}",
                           month_earned=f"{stats['month_earned']:.2f}",
                           bot_username=bot_info.username,
                           user_id=callback.from_user.id)
    
    await safe_edit_message(callback, referral_text, reply_markup=get_referral_keyboard(user['language']), parse_mode='HTML', photo_path="referralsystem.jpg")


@dp.callback_query(F.data == "change_lang")
async def change_language(callback: CallbackQuery):
    """Смена языка"""
    user = await db.get_user(callback.from_user.id)
    language = (user.get('language') if user else None) or 'ru'
    
    await safe_edit_message(
        callback,
        get_text("start", language),
        reply_markup=get_language_keyboard(),
        parse_mode='HTML',
        photo_path="language.png"
    )




@dp.message(F.text.in_(["🔐 Software"]))
async def show_stealer(message: Message, state: FSMContext):
    """Показать информацию о software"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    description = get_text("stealer_description", user['language'])
    
    stealer_text = get_text("stealer", user['language'], description=description)
    
    # Ищем товар "Software" в базе для кнопки покупки
    products = await db.get_products("stealer")
    stealer_product = next((p for p in products if "Software" in p['name'] or ("Stealer" in p['name'] and "Traffic" not in p['name'])), None)
    
    # Если товар не найден, используем статическую цену 5000
    if not stealer_product:
        stealer_product = {'id': None, 'price': 5000.0}
    
    # Создаем кнопку покупки (всегда показываем, даже если товара нет в базе)
    builder = InlineKeyboardBuilder()
    buy_button_text = get_text("buy_button", user['language'])
    price = int(stealer_product['price']) if stealer_product['price'] == int(stealer_product['price']) else stealer_product['price']
    
    if stealer_product.get('id'):
        builder.add(InlineKeyboardButton(
            text=f"{buy_button_text} - {price}$",
            callback_data=f"buy_account_{stealer_product['id']}"
        ))
    else:
        # Если товара нет в базе, создаем специальный callback для обработки
        builder.add(InlineKeyboardButton(
            text=f"{buy_button_text} - {price}$",
            callback_data="buy_stealer_5000"
        ))
    
    await send_and_delete_previous(message, state, stealer_text, reply_markup=builder.as_markup(), main_keyboard=get_main_keyboard(user['language'], message.from_user.id, ADMIN_IDS), parse_mode='HTML', photo_path="stealer.png")


@dp.message(F.text.in_(["📊 Трафик для software", "📊 Traffic for software", "📊 Tráfico para software", "📊 حركة المرور للـ software", "📊 Трафик для стиллера", "📊 Traffic for stealer", "📊 Tráfico para stealer", "📊 حركة المرور للستيلر"]))
async def show_traffic(message: Message, state: FSMContext):
    """Показать информацию о трафике для software"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    
    # Получаем товар "Трафик для software" из базы
    products = await db.get_products("stealer")
    traffic_product = next((p for p in products if "Трафик" in p['name'] or "Traffic" in p['name'] or "Tráfico" in p['name']), None)
    
    # Если товар не найден в базе, используем данные по умолчанию
    if not traffic_product:
        traffic_product = {
            'id': None,
            'name': get_text("traffic_title", user['language']),
            'description': None,  # Будет сформировано из переводов
            'price': 1500.0
        }
    
    # Формируем текст с информацией о товаре
    traffic_title = get_text("traffic_title", user['language'])
    buy_button_text = get_text("buy_button", user['language'])
    
    base_price = float(traffic_product['price'])
    discounted_price, discount_percent = await calculate_discounted_price(base_price, ["traffic", "stealer", "all"])
    price_label = get_text("price_label", user['language'])
    price_text = f"💰 <b>{price_label}</b> " + format_discounted_price_line(base_price, discounted_price, discount_percent)
    
    # Формируем описание из переводов (всегда используем переводы, независимо от наличия описания в БД)
    service_label = get_text("traffic_service_label", user['language'])
    volume_label = get_text("traffic_volume_label", user['language'])
    features_title = get_text("traffic_features_title", user['language'])
    
    traffic_text = f"""📊 <b>{traffic_title}</b>

<b>{service_label}</b> {get_text("traffic_service", user['language'])}

<b>{volume_label}</b> {get_text("traffic_volume", user['language'])}

<b>{features_title}</b>
• {get_text("traffic_feature_1", user['language'])}
• {get_text("traffic_feature_2", user['language'])}
• {get_text("traffic_feature_3", user['language'])}
• {get_text("traffic_feature_4", user['language'])}
"""
    
    traffic_text += f"\n\n{price_text}"
    
    # Создаем кнопку покупки (всегда показываем, даже если товара нет в базе)
    builder = InlineKeyboardBuilder()
    button_price_display = format_price_display(discounted_price)
    if traffic_product.get('id'):
        builder.add(InlineKeyboardButton(
            text=f"{buy_button_text} - {button_price_display}$",
            callback_data=f"buy_account_{traffic_product['id']}"
        ))
    else:
        # Если товара нет в базе, создаем специальный callback для обработки
        builder.add(InlineKeyboardButton(
            text=f"{buy_button_text} - {button_price_display}$",
            callback_data="buy_traffic_1500"
        ))
    
    await send_and_delete_previous(message, state, traffic_text, reply_markup=builder.as_markup(), main_keyboard=get_main_keyboard(user['language'], message.from_user.id, ADMIN_IDS), parse_mode='HTML', photo_path="traffic.png")


@dp.message(F.text.in_(["🤝 Реферальная система", "🤝 Referral system", "🤝 Sistema de referidos", "🤝 نظام الإحالات"]))
async def show_referral_system_info(message: Message, state: FSMContext):
    """Показать информацию о реферальной системе"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    info_text = get_text("referral_system_info", user['language'])
    
    await send_and_delete_previous(
        message,
        state,
        info_text,
        main_keyboard=get_main_keyboard(user['language'], message.from_user.id, ADMIN_IDS),
        parse_mode='HTML',
        photo_path="referralsystem.jpg"
    )


def calculate_session_price(quantity: int) -> float:
    """Расчет цены за сессии в зависимости от количества"""
    for tier in SESSION_PRICE_TIERS:
        price = get_session_price_value(tier["key"])
        tier_min = tier["min"]
        tier_max = tier["max"]
        if tier_max is None and quantity >= tier_min:
            return price
        if tier_min <= quantity <= tier_max:
            return price
    return get_session_price_value("session_price_1_9")


def generate_session_string() -> str:
    """Генерация строки сессии в нужном формате"""
    # Формат: 3:1763132067.5.0.1763132067276:KurQsg:73e3.1.2:1|943589728.-1.2.3:1763132067|3:11391881.471605.fLUZQ2UrloP_9pP-pM73kDhzPkM
    # Структура: 3:timestamp1.timestamp2.timestamp3:random_str1:random_str2.random_str3.random_str4:1|random_num1.-1.2.3:timestamp4|3:random_num2.random_num3.random_str5
    
    # Генерируем случайные числа и строки, сохраняя структуру
    timestamp1 = random.randint(1000000000, 9999999999)
    timestamp2 = random.randint(1, 9)
    timestamp3 = random.randint(0, 9)
    timestamp4 = random.randint(1000000000000, 9999999999999)
    timestamp5 = random.randint(1000000000, 9999999999)
    
    # Случайные строки (буквы и цифры)
    random_str1 = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
    random_str2 = ''.join(random.choices(string.ascii_letters + string.digits, k=4))
    random_str3 = ''.join(random.choices(string.ascii_letters + string.digits, k=1))
    random_str4 = ''.join(random.choices(string.ascii_letters + string.digits, k=1))
    random_str5 = ''.join(random.choices(string.ascii_letters + string.digits, k=random.randint(20, 30)))
    
    random_num1 = random.randint(100000000, 999999999)
    random_num2 = random.randint(10000000, 99999999)
    random_num3 = random.randint(100000, 999999)
    
    # Собираем строку сессии
    session_str = f"3:{timestamp1}.{timestamp2}.{timestamp3}.{timestamp4}:{random_str1}:{random_str2}.{random_str3}.{random_str4}:1|{random_num1}.-1.2.3:{timestamp5}|3:{random_num2}.{random_num3}.{random_str5}"
    
    return session_str


async def create_session_files(quantity: int) -> str:
    """Создание файлов с сессиями. Возвращает путь к файлу"""
    if quantity == 1:
        # Создаем один .session файл
        session_content = generate_session_string()
        filename = f"{random.randint(100000, 999999999)}.session"
        filepath = os.path.join(tempfile.gettempdir(), filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(session_content)
        
        return filepath
    else:
        # Создаем архив с несколькими сессиями
        zip_filename = f"{random.randint(100000, 999999999)}.zip"
        zip_filepath = os.path.join(tempfile.gettempdir(), zip_filename)
        
        with zipfile.ZipFile(zip_filepath, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for i in range(quantity):
                session_content = generate_session_string()
                session_filename = f"{random.randint(100000, 999999999)}.session"
                zipf.writestr(session_filename, session_content)
        
        return zip_filepath


async def send_purchase_log(
    user_data,
    telegram_user,
    details: str,
    filepath: str | None = None,
    chat_type: Literal["general", "sessions"] = "general"
):
    """Sends purchase information to log chat"""
    # Determine purchase type
    purchase_type = "Purchase"
    
    if "sessions" in details.lower() or "сесси" in details.lower():
        purchase_type = "Session purchase"
    elif "stealer" in details.lower() or "software" in details.lower() or "стиллер" in details.lower():
        purchase_type = "Software purchase"
    elif "traffic" in details.lower() or "трафик" in details.lower():
        purchase_type = "Traffic purchase"
    
    # Extract amount from details
    amount_match = re.search(r'Amount:\s*([\d.]+)', details)
    if not amount_match:
        amount_match = re.search(r'([\d.]+)\$', details)
    
    amount_text = ""
    balance_after_text = ""
    if amount_match:
        amount = float(amount_match.group(1))
        amount_text = f"<b>Amount:</b> <code>{amount:.2f}$</code>\n"
        
        # Calculate balance after purchase
        current_balance = float(user_data.get('balance', 0))
        balance_after = current_balance  # Balance already updated, so this is after purchase
        balance_after_text = f"<b>Balance after:</b> <code>{balance_after:.2f}$</code>\n"
    
    # Extract product name and quantity
    product_info = ""
    if "sessions:" in details.lower():
        sessions_match = re.search(r'sessions:\s*(\d+)', details, re.IGNORECASE)
        if sessions_match:
            quantity = sessions_match.group(1)
            product_info = f"<b>Quantity:</b> <code>{quantity}</code> sessions\n"
    elif "stealer" in details.lower():
        stealer_match = re.search(r':\s*([^\n]+)', details)
        if stealer_match:
            product_name = stealer_match.group(1).replace("Amount:", "").strip()
            if product_name and not product_name.startswith("Amount"):
                product_info = f"<b>Product:</b> {product_name}\n"
    elif "traffic" in details.lower():
        traffic_match = re.search(r':\s*([^\n]+)', details)
        if traffic_match:
            product_name = traffic_match.group(1).replace("Amount:", "").strip()
            if product_name and not product_name.startswith("Amount"):
                product_info = f"<b>Product:</b> {product_name}\n"
    
    # Get referrer username
    referrer_username = "none"
    if user_data.get('referrer_id'):
        referrer = await db.get_user(user_data['referrer_id'])
        if referrer and referrer.get('username'):
            referrer_username = f"@{referrer['username']}"
        else:
            referrer_username = f"ID {user_data['referrer_id']}"
    
    caption = (
        f"<b>{purchase_type}</b>\n"
        f"─────────────────────\n\n"
        f"{amount_text}"
        f"{product_info}"
        f"{balance_after_text}"
        f"─────────────────────\n"
        f"<b>User</b>\n"
        f"─────────────────────\n"
        f"{format_user_log_info(user_data, telegram_user)}\n"
        f"<b>Referrer Username:</b> <i>{referrer_username}</i>"
    )
    
    await send_log_message(caption, filepath, chat_type=chat_type)


@dp.message(F.text.in_(["📱 Сессии", "📱 Sessions", "📱 Sesiones", "📱 الجلسات"]))
async def show_sessions(message: Message, state: FSMContext):
    """Показать сессии"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    
    # Информация о ценах
    sessions_text = get_text("sessions", user['language']) + "\n\n"
    sessions_text += get_session_prices_description(user['language']) + "\n"
    sessions_text += f"<i>{get_text('select_session_quantity', user['language'])}</i>"
    
    await send_and_delete_previous(
        message, state, sessions_text,
        reply_markup=get_session_quantity_keyboard(user['language']),
        parse_mode='HTML',
        photo_path="sessions.jpeg"
    )


@dp.message(F.text.in_(["❓ FAQ", "❓ Preguntas Frecuentes", "❓ الأسئلة الشائعة"]))
async def show_faq(message: Message, state: FSMContext):
    """Показать FAQ"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    await send_and_delete_previous(message, state, get_text("faq", user['language']), main_keyboard=get_main_keyboard(user['language'], message.from_user.id, ADMIN_IDS), parse_mode='HTML')


@dp.message(F.text.in_(["💬 Поддержка", "💬 Support", "💬 Soporte", "💬 الدعم"]))
async def show_support(message: Message, state: FSMContext):
    """Показать поддержку"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    await send_and_delete_previous(message, state, get_text("support", user['language']), main_keyboard=get_main_keyboard(user['language'], message.from_user.id, ADMIN_IDS), parse_mode='HTML', photo_path="support.png")


@dp.message(F.text.in_(["📜 Политика конфиденциальности", "📜 Privacy Policy", "📜 Política de privacidad", "📜 سياسة الخصوصية"]))
async def show_privacy_policy(message: Message, state: FSMContext):
    """Показать политику конфиденциальности"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    await send_and_delete_previous(
        message,
        state,
        get_text("privacy_policy", user['language']),
        main_keyboard=get_main_keyboard(user['language'], message.from_user.id, ADMIN_IDS),
        parse_mode='HTML'
    )


@dp.callback_query(F.data.startswith("buy_stealer_"))
async def buy_stealer_fallback(callback: CallbackQuery):
    """Покупка software (fallback если товара нет в базе)"""
    async def send_alert(text):
        await callback.answer(text, show_alert=True)
    
    if not await check_user_access(callback.from_user.id, send_func=send_alert):
        return
    
    user = await db.get_user(callback.from_user.id)
    
    # Пытаемся найти товар "Software" в базе
    products = await db.get_products("stealer")
    product = next((p for p in products if "Software" in p['name'] or ("Stealer" in p['name'] and "Traffic" not in p['name'])), None)
    
    if product:
        # Используем стандартный обработчик покупки
        callback.data = f"buy_account_{product['id']}"
        await buy_account(callback)
        return
    
    # Фолбэк покупка без товара в базе
    price = 5000.0
    if user['balance'] < price:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text=get_text("top_up_balance", user['language']), callback_data="deposit")
        ]])
        await callback.message.edit_text(
            get_text("insufficient_balance", user['language'],
                     balance=f"{user['balance']:.2f}", required=f"{price:.2f}"),
            reply_markup=keyboard,
            parse_mode='HTML'
        )
        await callback.answer()
        return
    
    await db.update_user_balance(callback.from_user.id, -price)
    await db.add_purchase(callback.from_user.id, "stealer", 0, price)
    
    stealer_name = get_text("stealer_fallback_product_name", user['language'])
    transaction_desc = get_text("transaction_purchase", user['language'], product_name=stealer_name)
    await db.add_transaction(callback.from_user.id, "purchase", price, transaction_desc)
    await reward_referrer_for_purchase(user, callback.from_user, stealer_name, price)
    await send_purchase_log(
        user,
        callback.from_user,
        details=f"Purchased stealer (fallback): {stealer_name}\nAmount: {price:.2f}$"
    )
    
    await callback.answer(get_text("stealer_purchase_success", user['language']), show_alert=True)
    await callback.message.delete()


@dp.callback_query(F.data.startswith("buy_traffic_"))
async def buy_traffic_fallback(callback: CallbackQuery):
    """Покупка трафика (fallback если товара нет в базе)"""
    async def send_alert(text):
        await callback.answer(text, show_alert=True)
    
    if not await check_user_access(callback.from_user.id, send_func=send_alert):
        return
    
    user = await db.get_user(callback.from_user.id)
    
    # Пытаемся найти товар "Трафик для software" в базе
    products = await db.get_products("stealer")
    product = next((p for p in products if "Трафик" in p['name'] or "Traffic" in p['name'] or "Tráfico" in p['name']), None)
    
    if not product:
        price = 1500.0
        if user['balance'] < price:
            keyboard = InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text=get_text("top_up_balance", user['language']), callback_data="deposit")
            ]])
            await callback.message.edit_text(
                get_text("insufficient_balance", user['language'],
                         balance=f"{user['balance']:.2f}", required=f"{price:.2f}"),
                reply_markup=keyboard,
                parse_mode='HTML'
            )
            await callback.answer()
            return
        
        await db.update_user_balance(callback.from_user.id, -price)
        await db.add_purchase(callback.from_user.id, "stealer", -1, price)
        
        traffic_name = get_text("traffic_fallback_product_name", user['language'])
        transaction_desc = get_text("transaction_purchase", user['language'], product_name=traffic_name)
        await db.add_transaction(callback.from_user.id, "purchase", price, transaction_desc)
        await reward_referrer_for_purchase(user, callback.from_user, traffic_name, price)
        await send_purchase_log(
            user,
            callback.from_user,
            details=f"Purchased traffic (fallback): {traffic_name}\nAmount: {price:.2f}$"
        )
        
        await callback.answer(get_text("traffic_purchase_success", user['language']), show_alert=True)
        await callback.message.delete()
        return
    
    # Используем стандартный обработчик покупки
    callback.data = f"buy_account_{product['id']}"
    await buy_account(callback)


async def notify_referrer_new_referral(referrer_id: int, new_user):
    """Notify referrer about new referral registration"""
    try:
        ref_user = await db.get_user(referrer_id)
        if not ref_user:
            return
        
        ref_language = ref_user.get('language', 'ru')
        
        if new_user.username:
            referral_mention = f"@{new_user.username}"
        else:
            display_name = new_user.full_name or str(new_user.id)
            referral_mention = f"<a href=\"tg://user?id={new_user.id}\">{display_name}</a>"
        
        notification_text = get_text(
            "new_referral_notification",
            ref_language,
            referral=referral_mention
        )
        
        await bot.send_message(referrer_id, notification_text, parse_mode='HTML')
    except Exception as e:
        logger.debug(f"Failed to notify referrer about new referral {referrer_id}: {e}")


async def reward_referrer_for_topup(buyer_user: Dict, buyer_tg_user, topup_amount: float):
    """Reward referrer when referral tops up balance (5% commission)"""
    referrer_id = buyer_user.get('referrer_id')
    if not referrer_id:
        return
    
    commission_percent = 5
    ref_commission = topup_amount * (commission_percent / 100)
    
    await db.update_user_ref_balance(referrer_id, ref_commission)
    ref_user = await db.get_user(referrer_id)
    ref_language = ref_user.get('language', 'ru') if ref_user else 'ru'
    
    transaction_desc_ref = get_text("transaction_ref_topup", ref_language, amount=f"{topup_amount:.2f}")
    await db.add_transaction(referrer_id, "ref_earn", ref_commission, transaction_desc_ref)


async def reward_referrer_for_purchase(buyer_user: Dict, buyer_tg_user, product_name: str, purchase_amount: float):
    """Reward and notify referrer about purchase"""
    referrer_id = buyer_user.get('referrer_id')
    if not referrer_id:
        return
    
    commission_percent = 5
    ref_commission = purchase_amount * (commission_percent / 100)
    
    await db.update_user_ref_balance(referrer_id, ref_commission)
    ref_user = await db.get_user(referrer_id)
    ref_language = ref_user.get('language', 'ru') if ref_user else 'ru'
    
    transaction_desc_ref = get_text("transaction_ref_earn", ref_language, product_name=product_name)
    await db.add_transaction(referrer_id, "ref_earn", ref_commission, transaction_desc_ref)
    
    if buyer_tg_user.username:
        referral_mention = f"@{buyer_tg_user.username}"
    else:
        display_name = buyer_tg_user.full_name or str(buyer_tg_user.id)
        referral_mention = f"<a href=\"tg://user?id={buyer_tg_user.id}\">{display_name}</a>"
    
    # Format notification like screenshot 2
    notification_text = get_text(
        "referrer_purchase_notification",
        ref_language,
        referral=referral_mention,
        product_name=product_name,
        purchase_amount=f"{purchase_amount:.2f}",
        commission_percent=commission_percent,
        commission_amount=f"{ref_commission:.2f}",
    )
    try:
        await bot.send_message(referrer_id, notification_text, parse_mode='HTML')
    except Exception as e:
        logger.debug(f"Failed to notify referrer {referrer_id}: {e}")


@dp.callback_query(F.data.startswith("buy_account_"))
async def buy_account(callback: CallbackQuery):
    """Покупка аккаунта"""
    async def send_alert(text):
        await callback.answer(text, show_alert=True)
    
    if not await check_user_access(callback.from_user.id, send_func=send_alert):
        return
    
    product_id = int(callback.data.split("_")[2])
    
    # Получаем продукт
    products = await db.get_products()
    product = next((p for p in products if p['id'] == product_id), None)
    
    if not product:
        user = await db.get_user(callback.from_user.id)
        await callback.answer(get_text("product_not_found", user['language']), show_alert=True)
        return
    
    # Получаем актуальные данные пользователя
    user = await db.get_user(callback.from_user.id)
    
    discount_keys = get_discount_keys_for_product(product)
    final_price, discount_percent = await calculate_discounted_price(product['price'], discount_keys)
    
    if user['balance'] < final_price:
        # Показываем кнопку пополнить баланс
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text=get_text("top_up_balance", user['language']), callback_data="deposit")
        ]])
        
        await callback.message.edit_text(
            get_text("insufficient_balance", user['language'],
                    balance=f"{user['balance']:.2f}", required=f"{final_price:.2f}"),
            reply_markup=keyboard,
            parse_mode='HTML'
        )
        await callback.answer()
        return
    
    # Покупка
    await db.update_user_balance(callback.from_user.id, -final_price)
    await db.add_purchase(callback.from_user.id, product['type'], product_id, final_price)
    transaction_desc = get_text("transaction_purchase", user['language'], product_name=product['name'])
    await db.add_transaction(callback.from_user.id, "purchase", final_price, transaction_desc)
    
    await reward_referrer_for_purchase(user, callback.from_user, product['name'], final_price)
    
    log_details = None
    if product.get('type') == "stealer":
        product_name = product.get('name', 'Software')
        if is_traffic_product_name(product_name):
            log_details = f"Purchased traffic: {product_name}\nAmount: {final_price:.2f}$"
        else:
            log_details = f"Purchased stealer: {product_name}\nAmount: {final_price:.2f}$"
    
    if log_details:
        await send_purchase_log(user, callback.from_user, log_details)
    
    await callback.answer(get_text("account_bought", user['language']), show_alert=True)
    await callback.message.delete()


@dp.callback_query(F.data.startswith("session_qty_"))
async def process_session_quantity(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора количества сессий"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    user = await db.get_user(callback.from_user.id)
    
    if callback.data == "session_qty_custom":
        # Запрашиваем свое количество
        await safe_edit_message(
            callback,
            get_text("enter_session_quantity", user['language']),
            reply_markup=None,
            parse_mode='HTML',
            photo_path="sessions.jpeg"
        )
        await state.set_state(PaymentStates.waiting_session_quantity)
        await callback.answer()
        return
    
    # Извлекаем количество из callback_data
    try:
        quantity = int(callback.data.split("_")[2])
    except (ValueError, IndexError):
        await callback.answer(get_text("invalid_quantity", user['language']), show_alert=True)
        return
    
    if quantity > MAX_SESSIONS_PER_PURCHASE:
        await callback.answer(get_text("session_limit", user['language']), show_alert=True)
        return
    
    # Рассчитываем цену
    price_per_session = calculate_session_price(quantity)
    total_price = price_per_session * quantity
    
    # Показываем подтверждение
    await show_session_confirmation(callback, user, quantity, price_per_session, total_price, state)


@dp.message(PaymentStates.waiting_session_quantity)
async def process_custom_session_quantity(message: Message, state: FSMContext):
    """Обработка ввода своего количества сессий"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    
    try:
        quantity = int(message.text)
    except ValueError:
        await message.answer(get_text("invalid_quantity", user['language']))
        return
    
    if quantity <= 0:
        await message.answer(get_text("invalid_quantity", user['language']))
        return
    
    if quantity > MAX_SESSIONS_PER_PURCHASE:
        await message.answer(get_text("session_limit", user['language']))
        return
    
    # Рассчитываем цену
    price_per_session = calculate_session_price(quantity)
    total_price = price_per_session * quantity
    
    # Создаем временное сообщение для подтверждения
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=get_text("confirm_purchase", user['language']), callback_data=f"confirm_session_{quantity}"))
    builder.add(InlineKeyboardButton(text=get_text("cancel", user['language']), callback_data="cancel_session"))
    builder.adjust(1, 1)
    
    confirmation_text = (
        f"📱 <b>{get_text('purchase_confirmation', user['language'])}</b>\n\n"
        f"📊 <b>{get_text('session_quantity', user['language'])}</b> {quantity}\n"
        f"💰 <b>{get_text('price_per_piece', user['language'])}</b> {price_per_session:.2f}$\n"
        f"💵 <b>{get_text('total', user['language'])}</b> {total_price:.2f}$\n\n"
    )
    
    if user['balance'] < total_price:
        confirmation_text += (
            f"{get_text('insufficient_balance', user['language'], balance=f'{user['balance']:.2f}', required=f'{total_price:.2f}')}\n\n"
            f"{get_text('top_up_to_continue', user['language'])}"
        )
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(text=get_text("top_up_balance", user['language']), callback_data="deposit"))
        builder.add(InlineKeyboardButton(text=get_text("cancel", user['language']), callback_data="cancel_session"))
        builder.adjust(1, 1)
    else:
        confirmation_text += f"✅ {get_text('confirm_purchase_prompt', user['language'])}"
    
    await message.answer(confirmation_text, reply_markup=builder.as_markup(), parse_mode='HTML')
    await state.clear()


async def show_session_confirmation(callback: CallbackQuery, user: dict, quantity: int, price_per_session: float, total_price: float, state: FSMContext):
    """Показать подтверждение покупки сессий"""
    builder = InlineKeyboardBuilder()
    
    confirmation_text = (
        f"📱 <b>{get_text('purchase_confirmation', user['language'])}</b>\n\n"
        f"📊 <b>{get_text('session_quantity', user['language'])}</b> {quantity}\n"
        f"💰 <b>{get_text('price_per_piece', user['language'])}</b> {price_per_session:.2f}$\n"
        f"💵 <b>{get_text('total', user['language'])}</b> {total_price:.2f}$\n\n"
    )
    
    if user['balance'] < total_price:
        confirmation_text += (
            f"❌ <b>Недостаточно средств!</b>\n\n"
            f"💵 <b>Ваш баланс:</b> {user['balance']:.2f}$\n"
            f"💰 <b>Требуется:</b> {total_price:.2f}$\n\n"
            f"Пополните баланс для продолжения."
        )
        builder.add(InlineKeyboardButton(text=get_text("top_up_balance", user['language']), callback_data="deposit"))
        builder.add(InlineKeyboardButton(text=get_text("cancel", user['language']), callback_data="cancel_session"))
    else:
        confirmation_text += "✅ Подтвердите покупку:"
        builder.add(InlineKeyboardButton(text=get_text("confirm_purchase", user['language']), callback_data=f"confirm_session_{quantity}"))
        builder.add(InlineKeyboardButton(text=get_text("cancel", user['language']), callback_data="cancel_session"))
    
    builder.adjust(1, 1)
    await safe_edit_message(callback, confirmation_text, reply_markup=builder.as_markup(), parse_mode='HTML', photo_path="sessions.jpeg")
    await callback.answer()
    await state.clear()


@dp.callback_query(F.data.startswith("confirm_session_"))
async def confirm_session_purchase(callback: CallbackQuery, state: FSMContext):
    """Подтверждение и обработка покупки сессий"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    try:
        quantity = int(callback.data.split("_")[2])
    except (ValueError, IndexError):
        user = await db.get_user(callback.from_user.id)
        await callback.answer(get_text("invalid_quantity", user['language']), show_alert=True)
        return
    
    user = await db.get_user(callback.from_user.id)
    
    # Рассчитываем цену
    price_per_session = calculate_session_price(quantity)
    total_price = price_per_session * quantity
    
    # Проверяем баланс
    if user['balance'] < total_price:
        await callback.answer(get_text("insufficient_balance", user['language'], 
                                      balance=f"{user['balance']:.2f}", required=f"{total_price:.2f}"), show_alert=True)
        return
    
    # Показываем сообщение о сборе сессий
    await callback.answer("⏳ Собираем сессии...", show_alert=False)
    
    # Редактируем сообщение с информацией о сборе
    await safe_edit_message(
        callback,
        "⏳ <b>Собираем сессии...</b>",
        parse_mode='HTML'
    )
    
    # Случайная задержка от 3 до 5 секунд
    delay = random.randint(3, 5)
    await asyncio.sleep(delay)
    
    try:
        # Создаем файлы с сессиями
        filepath = await create_session_files(quantity)
        
        # Списываем баланс
        await db.update_user_balance(callback.from_user.id, -total_price)
        
        # Добавляем покупку (обновляет счетчик accounts_bought на количество сессий)
        await db.add_purchase(callback.from_user.id, "sessions", 0, total_price, quantity=quantity)
        
        # Добавляем транзакцию
        transaction_desc = f"Покупка {quantity} сессий"
        await db.add_transaction(callback.from_user.id, "purchase", total_price, transaction_desc)
        await reward_referrer_for_purchase(user, callback.from_user, f"{quantity} сессий", total_price)
        
        # Отправляем файл
        file = FSInputFile(filepath)
        
        try:
            await callback.message.delete()
        except Exception:
            pass
        await callback.message.answer_document(
            document=file,
            caption=f"✅ <b>{get_text('purchase_completed', user['language'])}</b>\n\n"
                   f"📊 <b>{get_text('session_quantity', user['language'])}</b> {quantity}\n"
                   f"💵 <b>{get_text('deducted', user['language'])}</b> {total_price:.2f}$\n"
                   f"💰 <b>{get_text('balance_remaining', user['language'])}</b> {user['balance'] - total_price:.2f}$",
            parse_mode='HTML'
        )
        
        await send_purchase_log(
            user,
            callback.from_user,
            details=f"Purchased sessions: {quantity}\nAmount: {total_price:.2f}$",
            filepath=filepath,
            chat_type="sessions"
        )
        
        # Удаляем временный файл
        try:
            os.remove(filepath)
        except:
            pass
        
    except Exception as e:
        logger.error(f"Error creating session files: {e}", exc_info=True)
        await callback.message.edit_text(
            f"❌ <b>Ошибка при создании сессий</b>\n\n"
            f"Попробуйте позже или обратитесь в поддержку.",
            parse_mode='HTML'
        )


@dp.callback_query(F.data == "cancel_session")
async def cancel_session_purchase(callback: CallbackQuery, state: FSMContext):
    """Отмена покупки сессий"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    user = await db.get_user(callback.from_user.id)
    await callback.message.delete()
    await callback.answer("❌ Покупка отменена", show_alert=True)
    await state.clear()
    
    # Показываем меню сессий снова
    sessions_text = get_text("sessions", user['language']) + "\n\n"
    sessions_text += get_session_prices_description(user['language']) + "\n"
    sessions_text += f"<i>{get_text('select_session_quantity', user['language'])}</i>"
    
    await callback.message.answer(
        sessions_text,
        reply_markup=get_session_quantity_keyboard(user['language']),
        parse_mode='HTML'
    )


# Админ-панель
@dp.message(Command("admin"))
async def admin_panel(message: Message, state: FSMContext):
    """Админ-панель"""
    if message.from_user.id not in ADMIN_IDS:
        return
    
    # Гарантируем, что запись администратора существует в БД
    user = await db.get_user(message.from_user.id)
    if not user:
        await db.create_user(message.from_user.id, message.from_user.username)
        user = await db.get_user(message.from_user.id)

    await send_and_delete_previous(
        message, state,
        get_text("admin_panel", user['language']),
        reply_markup=get_admin_keyboard(user['language']),
        main_keyboard=get_main_keyboard(user['language'], message.from_user.id, ADMIN_IDS)
    )
    
    # Удаляем сообщение пользователя
    try:
        await bot.delete_message(message.chat.id, message.message_id)
    except:
        pass


@dp.message(F.text.in_(["🔧 Админ-панель", "🔧 Admin Panel", "🔧 Panel de Administración", "🔧 لوحة الإدارة"]))
async def admin_panel_button(message: Message, state: FSMContext):
    """Админ-панель через кнопку"""
    if message.from_user.id not in ADMIN_IDS:
        return
    
    # Гарантируем, что запись администратора существует в БД
    user = await db.get_user(message.from_user.id)
    if not user:
        await db.create_user(message.from_user.id, message.from_user.username)
        user = await db.get_user(message.from_user.id)

    await send_and_delete_previous(
        message, state,
        get_text("admin_panel", user['language']),
        reply_markup=get_admin_keyboard(user['language']),
        main_keyboard=get_main_keyboard(user['language'], message.from_user.id, ADMIN_IDS)
    )


@dp.callback_query(F.data == "back_to_profile")
async def back_to_profile(callback: CallbackQuery):
    """Вернуться в профиль"""
    user = await db.get_user(callback.from_user.id)
    
    # Логируем для отладки
    logger.info(f"back_to_profile: user_id={callback.from_user.id}, language={user.get('language') if user else None}")
    
    username_value = user.get('username')
    if username_value:
        username = f"<code>@{username_value}</code>"
    else:
        username = f"<code>@{callback.from_user.username}</code>" if callback.from_user.username else get_text("username_not_set", user['language'])
    
    profile_text = get_text("profile", user['language'],
                          username=username,
                          user_id=user['user_id'],
                          accounts_bought=user['accounts_bought'],
                          balance=f"{user['balance']:.2f}",
                          ref_count=user['ref_count'],
                          ref_balance=f"{user['ref_balance']:.2f}")
    
    await safe_edit_message(callback, profile_text, reply_markup=get_profile_keyboard(user['language']), parse_mode='HTML', photo_path="profile.jpeg")


@dp.callback_query(F.data == "back_to_wallet")
async def back_to_wallet(callback: CallbackQuery):
    """Вернуться в кошелёк"""
    await show_wallet(callback)


@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    """Вернуться в главное меню"""
    user = await db.get_user(callback.from_user.id)
    welcome_text = get_text("welcome_back", user['language'])
    # НЕ удаляем текущее сообщение - меню должны оставаться видимыми
    # Отправляем новое сообщение с ReplyKeyboard только если она ещё не установлена
    
    data = await state.get_data()
    keyboard_installed = data.get('keyboard_installed', False)
    
    sent_message = await bot.send_message(
        callback.from_user.id,
        welcome_text,
        reply_markup=get_main_keyboard(user['language'], callback.from_user.id, ADMIN_IDS) if not keyboard_installed else None,
        parse_mode='HTML'
    )
    await state.update_data(last_bot_message_id=sent_message.message_id, keyboard_installed=True)


# Админ обработчики
@dp.callback_query(F.data == "admin_prices")
async def admin_prices_menu(callback: CallbackQuery, state: FSMContext):
    """Меню изменения цен"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    text = build_session_prices_text()
    builder = build_session_prices_keyboard()
    
    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode='HTML')


@dp.callback_query(F.data.startswith("admin_session_price_"))
async def admin_session_price(callback: CallbackQuery, state: FSMContext):
    """Выбор диапазона цен на сессии"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    key = callback.data.split("admin_session_price_")[-1]
    tier = next((tier for tier in SESSION_PRICE_TIERS if tier["key"] == key), None)
    if not tier:
        await callback.answer("Диапазон не найден", show_alert=True)
        return
    
    current_price = get_session_price_value(key)
    await state.update_data(session_price_key=key)
    await callback.message.edit_text(
        f"Введите новую цену для {tier['title']}:\n"
        f"Текущая цена: <b>{current_price:.2f}$</b>",
        parse_mode='HTML'
    )
    await state.set_state(AdminStates.waiting_price)


@dp.callback_query(F.data.startswith("admin_set_price_"))
async def admin_set_price(callback: CallbackQuery, state: FSMContext):
    """Установка новой цены"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    product_id = int(callback.data.split("_")[3])
    products = await db.get_products()
    product = next((p for p in products if p['id'] == product_id), None)
    
    if not product:
        await callback.answer("Продукт не найден", show_alert=True)
        return
    
    await state.update_data(product_id=product_id)
    await callback.message.edit_text(f"Введите новую цену для {product['name']}:")
    await state.set_state(AdminStates.waiting_price)


@dp.message(AdminStates.waiting_price)
async def admin_price_set(message: Message, state: FSMContext):
    """Установка цены"""
    try:
        price = float(message.text.replace(",", "."))
    except ValueError:
        await message.answer("❌ Введите корректную цену")
        return
    
    data = await state.get_data()
    session_price_key = data.get('session_price_key')
    product_id = data.get('product_id')
    
    if session_price_key:
        # Проверяем, что цена находится в разумных пределах (от 0 до 100)
        if price < 0 or price > 100:
            await message.answer("❌ Цена должна быть в пределах от 0 до 100 $")
            return
        await db.set_setting(session_price_key, str(price))
        SESSION_PRICES[session_price_key] = price
        await state.clear()
        await message.answer(f"✅ Цена обновлена: {price:.2f} $")
        await message.answer(
            build_session_prices_text(),
            reply_markup=build_session_prices_keyboard().as_markup(),
            parse_mode='HTML'
        )
        return
    
    if not product_id:
        await message.answer("❌ Не удалось определить продукт для изменения цены")
        await state.clear()
        return
    
    async with aiosqlite.connect(db.db_path) as conn:
        await conn.execute("UPDATE products SET price = ? WHERE id = ?", (price, product_id))
        await conn.commit()
    
    await message.answer(f"✅ Цена обновлена: {price:.2f} $")
    await state.clear()


@dp.message(AdminStates.waiting_ban_time)
async def admin_ban_time(message: Message, state: FSMContext):
    """Установка времени бана"""
    data = await state.get_data()
    user_id = data['target_user_id']
    reason = data.get('ban_reason', '')
    time_input = message.text.lower().strip()
    
    if time_input == 'cancel':
        await message.answer("❌ Бан отменен")
        await state.clear()
        return
    
    from datetime import datetime, timedelta
    
    if time_input in ['permanent', 'perm', 'навсегда']:
        await db.ban_user(user_id, reason=reason, until=None)
        await message.answer(f"✅ Пользователь {user_id} забанен навсегда\nПричина: {reason}")
    else:
        try:
            days = int(time_input)
            ban_until = datetime.now() + timedelta(days=days)
            await db.ban_user(user_id, reason=reason, until=ban_until)
            await message.answer(
                f"✅ Пользователь {user_id} забанен на {days} дней\n"
                f"Причина: {reason}\n"
                f"До: {ban_until.strftime('%d.%m.%Y %H:%M')}"
            )
        except ValueError:
            await message.answer("❌ Введите корректное значение (число дней, 'permanent' или 'cancel')")
            return
    
    await state.clear()


@dp.callback_query(F.data == "admin_discounts")
async def admin_discounts_menu(callback: CallbackQuery, state: FSMContext):
    """Меню скидок"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    # Получаем текущие скидки из базы
    discounts = await db.get_setting("discounts", "{}")
    try:
        discounts_dict = json.loads(discounts) if discounts else {}
    except:
        discounts_dict = {}
    
    text = "🎫 Управление скидками\n\n"
    if discounts_dict:
        text += "Текущие скидки:\n"
        for key, value in discounts_dict.items():
            text += f"• {key}: {value}%\n"
        text += "\n"
    
    text += "Введите скидку в формате:\n"
    text += "<code>тип_скидки:процент</code>\n\n"
    text += "Примеры:\n"
    text += "• <code>all:10</code> - скидка 10% на все\n"
    text += "• <code>sessions:15</code> - скидка 15% на сессии\n"
    text += "• <code>stealer:20</code> - скидка 20% на software\n"
    text += "• <code>traffic:5</code> - скидка 5% на трафик для software\n\n"
    text += "Или 'clear' для очистки всех скидок"
    
    await callback.message.edit_text(text, parse_mode='HTML')
    await state.set_state(AdminStates.waiting_discount)
    await callback.answer()


@dp.message(AdminStates.waiting_discount)
async def admin_discount_set(message: Message, state: FSMContext):
    """Установка скидки"""
    if message.from_user.id not in ADMIN_IDS:
        return
    
    discounts = await db.get_setting("discounts", "{}")
    try:
        discounts_dict = json.loads(discounts) if discounts else {}
    except:
        discounts_dict = {}
    
    if message.text.lower().strip() == 'clear':
        discounts_dict = {}
        await db.set_setting("discounts", json.dumps(discounts_dict))
        await message.answer("✅ Все скидки очищены")
        await state.clear()
        return
    
    try:
        parts = message.text.split(':')
        if len(parts) != 2:
            raise ValueError
        
        discount_type = parts[0].strip()
        discount_percent = float(parts[1].strip())
        
        if discount_percent < 0 or discount_percent > 100:
            await message.answer("❌ Процент скидки должен быть от 0 до 100")
            return
        
        discounts_dict[discount_type] = discount_percent
        await db.set_setting("discounts", json.dumps(discounts_dict))
        await message.answer(f"✅ Скидка установлена: {discount_type} - {discount_percent}%")
        await state.clear()
    except (ValueError, IndexError):
        await message.answer("❌ Неверный формат. Используйте: тип:процент (например: all:10)")


@dp.callback_query(F.data == "admin_balance")
async def admin_balance_menu(callback: CallbackQuery, state: FSMContext):
    """Меню управления балансами"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="💰 Основной баланс", callback_data="admin_balance_main"))
    builder.add(InlineKeyboardButton(text="💎 Реферальный баланс", callback_data="admin_balance_ref"))
    builder.add(InlineKeyboardButton(text="👥 Количество рефералов", callback_data="admin_ref_count"))
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_admin"))
    builder.adjust(1)
    
    await callback.message.edit_text(
        "💵 Управление балансами\n\nВыберите что хотите изменить:",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "admin_balance_main")
async def admin_balance_main(callback: CallbackQuery, state: FSMContext):
    """Выбор основного баланса"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    await state.update_data(balance_type="main")
    await callback.message.edit_text("💵 Управление основным балансом\n\nВведите ID пользователя:")
    await state.set_state(AdminStates.waiting_balance_user)
    await callback.answer()


@dp.callback_query(F.data == "admin_balance_ref")
async def admin_balance_ref(callback: CallbackQuery, state: FSMContext):
    """Выбор реферального баланса"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    await state.update_data(balance_type="ref")
    await callback.message.edit_text("💎 Управление реферальным балансом\n\nВведите ID пользователя:")
    await state.set_state(AdminStates.waiting_balance_user)
    await callback.answer()


@dp.callback_query(F.data == "admin_ref_count")
async def admin_ref_count(callback: CallbackQuery, state: FSMContext):
    """Управление количеством рефералов"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    await callback.message.edit_text("👥 Управление количеством рефералов\n\nВведите ID пользователя:")
    await state.set_state(AdminStates.waiting_ref_count)
    await callback.answer()


@dp.message(AdminStates.waiting_balance_user)
async def admin_balance_user(message: Message, state: FSMContext):
    """Получение ID пользователя для изменения баланса"""
    try:
        user_id = int(message.text)
        user = await db.get_user(user_id)
        if not user:
            await message.answer("❌ Пользователь не найден")
            return
        
        data = await state.get_data()
        balance_type = data.get('balance_type', 'main')
        
        await state.update_data(target_user_id=user_id)
        
        if balance_type == "main":
            await message.answer(
                f"Пользователь: @{user['username'] or 'Не указан'}\n"
                f"Текущий основной баланс: {user['balance']:.2f} $\n\n"
                f"Введите новую сумму основного баланса:"
            )
        else:
            await message.answer(
                f"Пользователь: @{user['username'] or 'Не указан'}\n"
                f"Текущий реферальный баланс: {user['ref_balance']:.2f} $\n\n"
                f"Введите новую сумму реферального баланса:"
            )
        await state.set_state(AdminStates.waiting_balance_amount)
    except ValueError:
        await message.answer("❌ Введите корректный ID")


@dp.message(AdminStates.waiting_balance_amount)
async def admin_balance_amount(message: Message, state: FSMContext):
    """Установка нового баланса или количества рефералов"""
    try:
        data = await state.get_data()
        user_id = data['target_user_id']
        
        # Проверяем, редактируется ли количество рефералов
        if data.get('editing_ref_count'):
            ref_count = int(message.text)
            async with aiosqlite.connect(db.db_path) as conn:
                await conn.execute("UPDATE users SET ref_count = ? WHERE user_id = ?", (ref_count, user_id))
                await conn.commit()
            await message.answer(f"✅ Количество рефералов пользователя {user_id} установлено: {ref_count}")
            await state.clear()
            return
        
        amount = float(message.text)
        balance_type = data.get('balance_type', 'main')
        user = await db.get_user(user_id)
        
        if balance_type == "main":
            old_balance = user['balance']
            async with aiosqlite.connect(db.db_path) as conn:
                await conn.execute("UPDATE users SET balance = ? WHERE user_id = ?", (amount, user_id))
                await conn.commit()
            await db.add_transaction(user_id, "deposit", amount - old_balance, "Изменение основного баланса администратором")
            await message.answer(f"✅ Основной баланс пользователя {user_id} установлен: {amount:.2f} $")
        else:
            old_ref_balance = user['ref_balance']
            async with aiosqlite.connect(db.db_path) as conn:
                await conn.execute("UPDATE users SET ref_balance = ? WHERE user_id = ?", (amount, user_id))
                await conn.commit()
            await db.add_transaction(user_id, "deposit", amount - old_ref_balance, "Изменение реферального баланса администратором")
            await message.answer(f"✅ Реферальный баланс пользователя {user_id} установлен: {amount:.2f} $")
        
        await state.clear()
    except ValueError:
        await message.answer("❌ Введите корректное значение")


@dp.message(AdminStates.waiting_ref_count)
async def admin_ref_count_set(message: Message, state: FSMContext):
    """Установка количества рефералов"""
    try:
        user_id = int(message.text)
        user = await db.get_user(user_id)
        if not user:
            await message.answer("❌ Пользователь не найден")
            await state.clear()
            return
        
        await state.update_data(target_user_id=user_id)
        await message.answer(
            f"Пользователь: @{user['username'] or 'Не указан'}\n"
            f"Текущее количество рефералов: {user['ref_count']}\n\n"
            f"Введите новое количество рефералов:"
        )
        await state.set_state(AdminStates.waiting_balance_amount)  # Переиспользуем состояние
        await state.update_data(editing_ref_count=True)
    except ValueError:
        await message.answer("❌ Введите корректный ID")


@dp.callback_query(F.data == "admin_bans")
async def admin_bans_menu(callback: CallbackQuery, state: FSMContext):
    """Меню управления банами"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🔴 Прямой бан", callback_data="admin_ban_normal"))
    builder.add(InlineKeyboardButton(text="👻 Теневой бан", callback_data="admin_ban_shadow"))
    builder.add(InlineKeyboardButton(text="🔓 Разбан", callback_data="admin_unban"))
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_admin"))
    builder.adjust(1)
    
    await callback.message.edit_text(
        "🚫 Управление банами\n\nВыберите тип действия:",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "admin_ban_normal")
async def admin_ban_normal(callback: CallbackQuery, state: FSMContext):
    """Выбор прямого бана"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    await state.update_data(ban_type="normal")
    await callback.message.edit_text("🔴 Прямой бан\n\nВведите ID пользователя:")
    await state.set_state(AdminStates.waiting_ban_user)
    await callback.answer()


@dp.callback_query(F.data == "admin_ban_shadow")
async def admin_ban_shadow(callback: CallbackQuery, state: FSMContext):
    """Выбор теневого бана"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    await state.update_data(ban_type="shadow")
    await callback.message.edit_text("👻 Теневой бан\n\nВведите ID пользователя:")
    await state.set_state(AdminStates.waiting_ban_user)
    await callback.answer()


@dp.callback_query(F.data == "admin_unban")
async def admin_unban(callback: CallbackQuery, state: FSMContext):
    """Разбан пользователя"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    await callback.message.edit_text("🔓 Разбан\n\nВведите ID пользователя:")
    await state.set_state(AdminStates.waiting_ban_user)
    await state.update_data(ban_type="unban")
    await callback.answer()


@dp.message(AdminStates.waiting_ban_user)
async def admin_ban_user(message: Message, state: FSMContext):
    """Получение ID пользователя для бана"""
    try:
        user_id = int(message.text)
        user = await db.get_user(user_id)
        if not user:
            await message.answer("❌ Пользователь не найден")
            await state.clear()
            return
        
        data = await state.get_data()
        ban_type = data.get('ban_type', 'normal')
        
        if ban_type == "unban":
            await db.unban_user(user_id)
            await message.answer(f"✅ Пользователь {user_id} разбанен")
            await state.clear()
            return
        
        if ban_type == "shadow":
            # Для теневого бана сразу баним без причины
            await db.ban_user(user_id, reason="Shadow ban", shadow=True)
            await message.answer(f"✅ Пользователь {user_id} получил теневой бан")
            await state.clear()
            return
        
        # Для обычного бана спрашиваем причину
        await state.update_data(target_user_id=user_id)
        await message.answer(
            f"Пользователь: @{user['username'] or 'Не указан'}\n\n"
            f"Введите причину бана:"
        )
        await state.set_state(AdminStates.waiting_ban_reason)
    except ValueError:
        await message.answer("❌ Введите корректный ID")


@dp.message(AdminStates.waiting_ban_reason)
async def admin_ban_reason(message: Message, state: FSMContext):
    """Установка бана"""
    data = await state.get_data()
    user_id = data['target_user_id']
    ban_type = data.get('ban_type', 'normal')
    reason = message.text
    
    if ban_type == "shadow":
        await db.ban_user(user_id, reason=reason, shadow=True)
        await message.answer(f"✅ Пользователь {user_id} получил теневой бан\nПричина: {reason}")
        await state.clear()
    else:
        # Для прямого бана спрашиваем время
        await state.update_data(ban_reason=reason)
        await message.answer(
            f"Причина: {reason}\n\n"
            f"Введите время бана:\n"
            f"• 'permanent' или 'perm' для перманентного бана\n"
            f"• Количество дней (например: 7, 30)\n"
            f"• Или 'cancel' для отмены"
        )
        await state.set_state(AdminStates.waiting_ban_time)


@dp.callback_query(F.data == "admin_broadcasts")
async def admin_broadcasts_menu(callback: CallbackQuery):
    """Меню бродкастов"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    await callback.message.edit_text(
        "📢 Управление бродкастами",
        reply_markup=build_auto_broadcast_keyboard().as_markup()
    )


@dp.callback_query(F.data == "auto_broadcasts")
async def auto_broadcasts_menu(callback: CallbackQuery):
    """Меню автобродкастов"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    # Проверяем статус рассылки
    broadcast_running = await db.get_setting("broadcast_running", "false")
    is_running = broadcast_running == "true"
    
    await callback.message.edit_text(
        build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(is_running).as_markup(),
        parse_mode='HTML'
    )


@dp.callback_query(F.data == "create_broadcast")
async def create_broadcast(callback: CallbackQuery, state: FSMContext):
    """Создание бродкаста"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    await callback.message.edit_text("Введите текст бродкаста (можно с фото):")
    await state.set_state(AdminStates.waiting_broadcast)


@dp.callback_query(F.data == "autobc_add")
async def autobc_add_handler(callback: CallbackQuery, state: FSMContext):
    """Добавление нового автобродкаста"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    # Добавляем inline кнопку для отмены
    cancel_kb = InlineKeyboardBuilder()
    cancel_kb.add(InlineKeyboardButton(text="◀️ Отмена", callback_data="autobc_cancel"))
    
    await callback.message.edit_text(
        "➕ <b>Добавить текст</b>\n\n"
        "Введите время в формате:\n"
        "• 30s - 30 секунд\n"
        "• 30m - 30 минут\n"
        "• 2h - 2 часа\n"
        "• 1d - 1 день\n\n"
        "Или отправьте 'cancel' для отмены",
        parse_mode='HTML',
        reply_markup=cancel_kb.as_markup()
    )
    await state.set_state(AdminStates.waiting_autobc_interval)
    await callback.answer()


@dp.message(AdminStates.waiting_autobc_interval)
async def autobc_set_interval(message: Message, state: FSMContext):
    """Установка интервала для нового бродкаста"""
    if message.from_user.id not in ADMIN_IDS:
        return
    
    text = message.text.strip().lower()
    if text == 'cancel':
        await state.clear()
        
        # Возвращаемся в меню списка автобродкастов
        broadcast_running = await db.get_setting("broadcast_running", "false")
        is_running = broadcast_running == "true"
        
        await message.answer(
            "❌ Добавление отменено\n\n" + build_auto_broadcast_text(),
            reply_markup=build_auto_broadcast_list_keyboard(is_running).as_markup(),
            parse_mode='HTML'
        )
        return
    
    # Проверяем формат
    import re
    if not re.match(r'^\d+[smhd]$', text):
        await message.answer("❌ Неверный формат. Используйте: 30s, 30m, 2h, 1d")
        return
    
    interval_seconds = parse_interval(text)
    await state.update_data(autobc_interval=interval_seconds, autobc_interval_str=text)
    
    # Добавляем кнопку отмены
    cancel_kb = InlineKeyboardBuilder()
    cancel_kb.add(InlineKeyboardButton(text="◀️ Отмена", callback_data="autobc_cancel"))
    
    await message.answer(
        "✅ Интервал установлен\n\n"
        "Теперь отправьте текст для бродкаста (можно с фото):",
        parse_mode='HTML',
        reply_markup=cancel_kb.as_markup()
    )
    await state.set_state(AdminStates.waiting_autobc_text)


@dp.message(AdminStates.waiting_autobc_text)
async def autobc_set_text(message: Message, state: FSMContext):
    """Установка текста для нового бродкаста"""
    if message.from_user.id not in ADMIN_IDS:
        return
    
    data = await state.get_data()
    interval_seconds = data.get('autobc_interval', 3600)
    
    text = message.text or message.caption or ""
    photo_id = None
    
    if message.photo:
        photo_id = message.photo[-1].file_id
    
    if not text.strip() and not photo_id:
        await message.answer("❌ Отправьте текст или фото")
        return
    
    # Создаем новый бродкаст
    new_id = max([b['id'] for b in auto_broadcasts_list], default=0) + 1
    new_broadcast = {
        "id": new_id,
        "text": text,
        "photo_id": photo_id,
        "enabled": False,  # По умолчанию выключен
        "interval_seconds": interval_seconds,
        "last_sent": None
    }
    
    auto_broadcasts_list.append(new_broadcast)
    await save_auto_broadcasts()
    await state.clear()
    
    # Возвращаемся в меню списка автобродкастов
    broadcast_running = await db.get_setting("broadcast_running", "false")
    is_running = broadcast_running == "true"
    
    success_msg = (
        f"✅ Автобродкаст #{new_id} создан!\n"
        f"Интервал: {format_interval(interval_seconds)}\n"
        f"Статус: 🔴 Выключен\n\n"
    )
    
    await message.answer(
        success_msg + build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(is_running).as_markup(),
        parse_mode='HTML'
    )


@dp.callback_query(F.data.startswith("autobc_view_"))
async def autobc_view_handler(callback: CallbackQuery):
    """Просмотр конкретного автобродкаста"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    bc_id = int(callback.data.split("_")[-1])
    broadcast = next((b for b in auto_broadcasts_list if b['id'] == bc_id), None)
    
    if not broadcast:
        await callback.answer("❌ Бродкаст не найден", show_alert=True)
        return
    
    status = "🟢 Включен" if broadcast.get('enabled', False) else "🔴 Выключен"
    interval_str = format_interval(broadcast.get('interval_seconds', 3600))
    
    text = f"📝 <b>Автобродкаст #{bc_id}</b>\n\n"
    text += f"<b>Статус:</b> {status}\n"
    text += f"<b>Интервал:</b> {interval_str}\n"
    text += f"<b>Последняя отправка:</b> {format_last_sent(broadcast.get('last_sent'))}\n\n"
    
    broadcast_text = broadcast.get('text', '')
    if broadcast_text.strip():
        preview = broadcast_text.strip()
        if len(preview) > 500:
            preview = preview[:500] + "..."
        text += f"<b>Текст:</b>\n{preview}\n"
    
    if broadcast.get('photo_id'):
        text += "📷 Прикреплено фото\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=build_broadcast_item_keyboard(bc_id).as_markup(),
        parse_mode='HTML'
    )


@dp.callback_query(F.data.startswith("autobc_toggle_"))
async def autobc_toggle_handler(callback: CallbackQuery):
    """Включение/выключение конкретного бродкаста"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    bc_id = int(callback.data.split("_")[-1])
    broadcast = next((b for b in auto_broadcasts_list if b['id'] == bc_id), None)
    
    if not broadcast:
        await callback.answer("❌ Бродкаст не найден", show_alert=True)
        return
    
    broadcast['enabled'] = not broadcast.get('enabled', False)
    await save_auto_broadcasts()
    
    status_text = "включен" if broadcast['enabled'] else "выключен"
    await callback.answer(f"✅ Бродкаст #{bc_id} {status_text}")
    
    # Обновляем отображение
    status = "🟢 Включен" if broadcast['enabled'] else "🔴 Выключен"
    interval_str = format_interval(broadcast.get('interval_seconds', 3600))
    
    text = f"📝 <b>Автобродкаст #{bc_id}</b>\n\n"
    text += f"<b>Статус:</b> {status}\n"
    text += f"<b>Интервал:</b> {interval_str}\n"
    text += f"<b>Последняя отправка:</b> {format_last_sent(broadcast.get('last_sent'))}\n\n"
    
    broadcast_text = broadcast.get('text', '')
    if broadcast_text.strip():
        preview = broadcast_text.strip()
        if len(preview) > 500:
            preview = preview[:500] + "..."
        text += f"<b>Текст:</b>\n{preview}\n"
    
    if broadcast.get('photo_id'):
        text += "📷 Прикреплено фото\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=build_broadcast_item_keyboard(bc_id).as_markup(),
        parse_mode='HTML'
    )


@dp.callback_query(F.data.startswith("autobc_delete_"))
async def autobc_delete_handler(callback: CallbackQuery):
    """Удаление автобродкаста"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    bc_id = int(callback.data.split("_")[-1])
    
    global auto_broadcasts_list
    auto_broadcasts_list = [b for b in auto_broadcasts_list if b['id'] != bc_id]
    await save_auto_broadcasts()
    
    await callback.answer(f"✅ Бродкаст #{bc_id} удален")
    
    # Возвращаемся к списку
    broadcast_running = await db.get_setting("broadcast_running", "false")
    is_running = broadcast_running == "true"
    
    await callback.message.edit_text(
        build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(is_running).as_markup(),
        parse_mode='HTML'
    )


@dp.callback_query(F.data.startswith("autobc_edit_"))
async def autobc_edit_handler(callback: CallbackQuery, state: FSMContext):
    """Редактирование автобродкаста"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    bc_id = int(callback.data.split("_")[-1])
    broadcast = next((b for b in auto_broadcasts_list if b['id'] == bc_id), None)
    
    if not broadcast:
        await callback.answer("❌ Бродкаст не найден", show_alert=True)
        return
    
    await state.update_data(autobc_edit_id=bc_id)
    
    # Добавляем кнопку отмены
    cancel_kb = InlineKeyboardBuilder()
    cancel_kb.add(InlineKeyboardButton(text="◀️ Отмена", callback_data=f"autobc_view_{bc_id}"))
    
    await callback.message.edit_text(
        f"✏️ <b>Редактирование бродкаста #{bc_id}</b>\n\n"
        "Отправьте новый текст (можно с фото):",
        parse_mode='HTML',
        reply_markup=cancel_kb.as_markup()
    )
    await state.set_state(AdminStates.waiting_autobc_edit_text)
    await callback.answer()


@dp.message(AdminStates.waiting_autobc_edit_text)
async def autobc_edit_text(message: Message, state: FSMContext):
    """Сохранение отредактированного текста"""
    if message.from_user.id not in ADMIN_IDS:
        return
    
    data = await state.get_data()
    bc_id = data.get('autobc_edit_id')
    
    broadcast = next((b for b in auto_broadcasts_list if b['id'] == bc_id), None)
    if not broadcast:
        await message.answer("❌ Бродкаст не найден")
        await state.clear()
        return
    
    text = message.text or message.caption or ""
    photo_id = None
    
    if message.photo:
        photo_id = message.photo[-1].file_id
    
    broadcast['text'] = text
    broadcast['photo_id'] = photo_id
    
    await save_auto_broadcasts()
    await state.clear()
    
    # Возвращаемся в меню списка автобродкастов
    broadcast_running = await db.get_setting("broadcast_running", "false")
    is_running = broadcast_running == "true"
    
    await message.answer(
        f"✅ Бродкаст #{bc_id} обновлен!\n\n" + build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(is_running).as_markup(),
        parse_mode='HTML'
    )


@dp.callback_query(F.data == "autobc_cancel")
async def autobc_cancel_handler(callback: CallbackQuery, state: FSMContext):
    """Отмена создания/редактирования автобродкаста"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    await state.clear()
    
    # Возвращаемся в меню списка автобродкастов
    broadcast_running = await db.get_setting("broadcast_running", "false")
    is_running = broadcast_running == "true"
    
    await callback.message.edit_text(
        "❌ Отменено\n\n" + build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(is_running).as_markup(),
        parse_mode='HTML'
    )
    await callback.answer()


@dp.callback_query(F.data == "broadcast_start")
async def broadcast_start_handler(callback: CallbackQuery):
    """Запуск циклической рассылки"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    # Проверяем, есть ли включенные бродкасты
    enabled_broadcasts = [b for b in auto_broadcasts_list if b.get('enabled', False)]
    if not enabled_broadcasts:
        await callback.answer("❌ Нет включенных бродкастов!", show_alert=True)
        return
    
    # Запускаем рассылку
    await db.set_setting("broadcast_running", "true")
    await callback.answer("✅ Рассылка запущена!")
    
    # Обновляем отображение
    await callback.message.edit_text(
        build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(True).as_markup(),
        parse_mode='HTML'
    )


@dp.callback_query(F.data == "broadcast_stop")
async def broadcast_stop_handler(callback: CallbackQuery):
    """Остановка циклической рассылки"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    # Останавливаем рассылку
    await db.set_setting("broadcast_running", "false")
    await callback.answer("✅ Рассылка остановлена!")
    
    # Обновляем отображение
    await callback.message.edit_text(
        build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(False).as_markup(),
        parse_mode='HTML'
    )


# Добавляем новые состояния в AdminStates (нужно добавить в класс выше)
@dp.message(AdminStates.waiting_broadcast)
async def process_broadcast(message: Message, state: FSMContext):
    """Обработка бродкаста"""
    text = message.text or message.caption or ""
    photo_id = None
    
    if message.photo:
        photo_id = message.photo[-1].file_id
    
    # Сохраняем бродкаст в БД
    async with aiosqlite.connect(db.db_path) as conn:
        await conn.execute(
            "INSERT INTO broadcasts (text, photo_path, is_active) VALUES (?, ?, 1)",
            (text, photo_id)
        )
        await conn.commit()
    
    sent = await send_broadcast_to_all(text, photo_id)
    
    await message.answer(f"✅ Бродкаст отправлен {sent} пользователям")
    await state.clear()


@dp.callback_query(F.data == "back_to_admin")
async def back_to_admin(callback: CallbackQuery):
    """Вернуться в админ-панель"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    user = await db.get_user(callback.from_user.id)
    await callback.message.edit_text(
        get_text("admin_panel", user['language']),
        reply_markup=get_admin_keyboard(user['language'])
    )


@dp.callback_query(F.data == "admin_history")
async def admin_history(callback: CallbackQuery):
    """История транзакций"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    # Получаем последние транзакции
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        async with conn.execute("""
            SELECT t.*, u.username 
            FROM transactions t 
            LEFT JOIN users u ON t.user_id = u.user_id 
            ORDER BY t.created_at DESC 
            LIMIT 20
        """) as cursor:
            transactions = await cursor.fetchall()
    
    if not transactions:
        await callback.answer("История пуста", show_alert=True)
        return
    
    history_text = "📜 Последние транзакции:\n\n"
    for t in transactions:
        history_text += f"👤 @{t['username'] or 'Неизвестно'}\n"
        history_text += f"💰 {t['type']}: {t['amount']:.2f} $\n"
        history_text += f"📅 {t['created_at']}\n\n"
    
    await callback.message.edit_text(history_text[:4000])


@dp.callback_query(F.data == "admin_check")
async def admin_check(callback: CallbackQuery, state: FSMContext):
    """Чек - запрос ID или username пользователя"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="❌ Отмена", callback_data="back_to_admin"))
    
    await callback.message.edit_text(
        "🔍 <b>Чек</b>\n\n"
        "Введите ID или username пользователя:",
        reply_markup=builder.as_markup(),
        parse_mode='HTML'
    )
    await state.set_state(AdminStates.waiting_check_user)
    await callback.answer()


async def format_user_check_info(user: Dict) -> str:
    """Форматирование полной информации о пользователе для чека"""
    from datetime import datetime
    
    # Основная информация
    username = user.get('username') or 'Не указан'
    user_id = user['user_id']
    language = user.get('language', 'ru')
    lang_name = LANGUAGE_DISPLAY_NAMES.get(language, language)
    
    # Балансы
    balance = user.get('balance', 0.0)
    ref_balance = user.get('ref_balance', 0.0)
    
    # Статистика
    ref_count = user.get('ref_count', 0)
    accounts_bought = user.get('accounts_bought', 0)
    
    # Бан статус
    is_banned = user.get('is_banned', 0)
    is_shadow_banned = user.get('is_shadow_banned', 0)
    ban_reason = user.get('ban_reason')
    ban_until = user.get('ban_until')
    
    # Реферер
    referrer_id = user.get('referrer_id')
    referrer_info = "Нет"
    if referrer_id:
        referrer = await db.get_user(referrer_id)
        if referrer:
            referrer_username = referrer.get('username') or 'Не указан'
            referrer_info = f"@{referrer_username} (ID: {referrer_id})"
        else:
            referrer_info = f"ID: {referrer_id} (пользователь не найден)"
    
    # Дата регистрации
    created_at = user.get('created_at', 'Неизвестно')
    if created_at and created_at != 'Неизвестно':
        try:
            if isinstance(created_at, str):
                created_at_dt = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
            else:
                created_at_dt = created_at
            created_at = created_at_dt.strftime('%d.%m.%Y %H:%M:%S')
        except:
            pass
    
    # Получаем общую сумму пополнений
    total_deposits = await db.get_user_total_deposits(user_id)
    
    # Получаем общую сумму покупок аккаунтов
    total_account_purchases = await db.get_user_total_purchases(user_id)
    
    # Получаем транзакции
    transactions = await db.get_user_transactions(user_id, limit=10)
    transactions_text = ""
    if transactions:
        transactions_text = "\n\n📜 <b>Последние транзакции:</b>\n"
        for t in transactions[:5]:  # Показываем только последние 5
            trans_date = t.get('created_at', '')
            if trans_date:
                try:
                    if isinstance(trans_date, str):
                        trans_date_dt = datetime.fromisoformat(trans_date.replace('Z', '+00:00'))
                    else:
                        trans_date_dt = trans_date
                    trans_date = trans_date_dt.strftime('%d.%m.%Y %H:%M')
                except:
                    pass
            trans_type = t.get('type', 'unknown')
            trans_amount = t.get('amount', 0.0)
            trans_desc = t.get('description', '')
            transactions_text += f"• {trans_type}: {trans_amount:.2f}$"
            if trans_desc:
                transactions_text += f" ({trans_desc})"
            transactions_text += f"\n  📅 {trans_date}\n"
    else:
        transactions_text = "\n\n📜 <b>Транзакции:</b> Нет"
    
    # Получаем покупки
    purchases = await db.get_user_purchases(user_id, limit=10)
    purchases_text = ""
    if purchases:
        purchases_text = "\n\n🛒 <b>Последние покупки:</b>\n"
        for p in purchases[:5]:  # Показываем только последние 5
            purchase_type = p.get('product_type', 'unknown')
            purchase_amount = p.get('amount', 0.0)
            purchase_date = p.get('created_at', '')
            if purchase_date:
                try:
                    if isinstance(purchase_date, str):
                        purchase_date_dt = datetime.fromisoformat(purchase_date.replace('Z', '+00:00'))
                    else:
                        purchase_date_dt = purchase_date
                    purchase_date = purchase_date_dt.strftime('%d.%m.%Y %H:%M')
                except:
                    pass
            purchases_text += f"• {purchase_type}: {purchase_amount:.2f}$\n  📅 {purchase_date}\n"
    else:
        purchases_text = "\n\n🛒 <b>Покупки:</b> Нет"
    
    # Статус бана
    ban_status = "✅ Не забанен"
    if is_shadow_banned:
        ban_status = "👻 Теневой бан"
    elif is_banned:
        ban_status = "🔴 Забанен"
        if ban_reason:
            ban_status += f"\nПричина: {ban_reason}"
        if ban_until:
            try:
                if isinstance(ban_until, str):
                    ban_until_dt = datetime.fromisoformat(ban_until.replace('Z', '+00:00'))
                else:
                    ban_until_dt = ban_until
                ban_status += f"\nДо: {ban_until_dt.strftime('%d.%m.%Y %H:%M')}"
            except:
                ban_status += f"\nДо: {ban_until}"
    
    # Формируем итоговый текст
    text = f"""🔍 <b>Чек пользователя</b>

👤 <b>Основная информация:</b>
├ ID: <code>{user_id}</code>
├ Username: @{username}
├ Язык: {lang_name}
╰ Дата регистрации: {created_at}

💰 <b>Финансы:</b>
├ Основной баланс: <b>{balance:.2f} $</b>
├ Реферальный баланс: <b>{ref_balance:.2f} $</b>
├ Количество рефералов: <b>{ref_count}</b>
├ Куплено аккаунтов/сессий: <b>{accounts_bought}</b>
├ Общая сумма пополнений: <b>{total_deposits:.2f} $</b>
╰ Общая сумма покупок аккаунтов: <b>{total_account_purchases:.2f} $</b>

👥 <b>Реферальная система:</b>
╰ Реферер: {referrer_info}

🚫 <b>Статус:</b>
╰ {ban_status}{transactions_text}{purchases_text}"""
    
    return text


@dp.message(AdminStates.waiting_check_user)
async def admin_check_user(message: Message, state: FSMContext):
    """Обработка ввода ID или username для чека"""
    if message.from_user.id not in ADMIN_IDS:
        return
    
    user_input = message.text.strip()
    user = None
    
    # Пытаемся найти пользователя
    # Сначала пробуем как ID
    try:
        user_id = int(user_input)
        user = await db.get_user(user_id)
    except ValueError:
        # Если не число, пробуем как username
        user = await db.get_user_by_username(user_input)
    
    if not user:
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(text="❌ Отмена", callback_data="back_to_admin"))
        await message.answer(
            "❌ Пользователь не найден.\n\n"
            "Попробуйте ввести ID или username еще раз:",
            reply_markup=builder.as_markup()
        )
        return
    
    # Форматируем информацию о пользователе
    user_info = await format_user_check_info(user)
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_admin"))
    
    # Отправляем информацию (может быть длинной, поэтому разбиваем если нужно)
    if len(user_info) > 4000:
        # Если текст слишком длинный, отправляем частями
        parts = [user_info[i:i+4000] for i in range(0, len(user_info), 4000)]
        for i, part in enumerate(parts):
            if i == len(parts) - 1:
                await message.answer(part, reply_markup=builder.as_markup(), parse_mode='HTML')
            else:
                await message.answer(part, parse_mode='HTML')
    else:
        await message.answer(user_info, reply_markup=builder.as_markup(), parse_mode='HTML')
    
    await state.clear()


async def main():
    """Главная функция"""
    await db.init_db()
    await load_session_prices()
    await load_auto_broadcasts()
    
    global auto_broadcast_task
    auto_broadcast_task = asyncio.create_task(auto_broadcast_worker())
    
    # Добавляем админов в БД
    for admin_id in ADMIN_IDS:
        async with aiosqlite.connect(db.db_path) as conn:
            await conn.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (admin_id,))
            await conn.commit()
    
    logger.info("Бот запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

