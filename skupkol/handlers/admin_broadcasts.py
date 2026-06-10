"""Admin broadcasts handlers"""

import asyncio
import json
import re
import logging
from datetime import datetime
from typing import Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, CallbackQueryHandler, MessageHandler, filters
from telegram.constants import ParseMode

from database import db
from config import ADMIN_IDS
from handlers.admin import check_admin

logger = logging.getLogger(__name__)

# Conversation states for broadcasts
WAITING_BROADCAST, WAITING_AUTO_BC_INTERVAL, WAITING_AUTO_BC_TEXT, WAITING_AUTO_BC_EDIT_TEXT = range(4)
WAITING_BROADCAST_TARGET, WAITING_BROADCAST_USERNAME = range(4, 6)

# Global list of auto broadcasts
auto_broadcasts_list = []
auto_broadcast_task = None


# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================

def parse_interval(interval_str: str) -> int:
    """Преобразует строку вида '30s', '30m', '2h', '1d' в секунды"""
    interval_str = interval_str.strip().lower()
    if not interval_str:
        return 3600  # По умолчанию 1 час в секундах
    
    # Извлекаем число и единицу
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
    """Форматирует дату последней отправки"""
    if not value:
        return "—"
    try:
        dt = datetime.fromisoformat(value)
        return dt.strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return value


# ==================== РАБОТА С БАЗОЙ ДАННЫХ ====================

async def load_auto_broadcasts():
    """Загрузить список автобродкастов из БД"""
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
    """Сохранить список автобродкастов в БД"""
    await db.set_setting("auto_broadcasts_list", json.dumps(auto_broadcasts_list))


# ==================== ПОСТРОЕНИЕ ИНТЕРФЕЙСА ====================

def build_auto_broadcast_text() -> str:
    """Текст главного меню автобродкастов"""
    total = len(auto_broadcasts_list)
    enabled_count = sum(1 for b in auto_broadcasts_list if b.get('enabled', False))
    
    text = "🤖 <b>Auto Broadcast</b>\n\n"
    text += f"<b>Time:</b> Configured for each text (m/h/d)\n"
    text += f"<b>Current texts:</b> {enabled_count}/{total}\n\n"
    
    if total == 0:
        text += "<i>No created texts</i>\n"
    
    return text


def build_auto_broadcast_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура главного меню бродкастов"""
    keyboard = [
        [InlineKeyboardButton("📢 Create Broadcast", callback_data="create_broadcast")],
        [InlineKeyboardButton("🤖 Auto Broadcast", callback_data="auto_broadcasts")],
        [InlineKeyboardButton("◀️ Back", callback_data="admin_main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)


def build_broadcast_target_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора цели бродкаста"""
    keyboard = [
        [InlineKeyboardButton("🌐 For All", callback_data="broadcast_target_all")],
        [InlineKeyboardButton("👤 For User", callback_data="broadcast_target_user")],
        [InlineKeyboardButton("◀️ Back", callback_data="admin_broadcasts")]
    ]
    return InlineKeyboardMarkup(keyboard)


def build_auto_broadcast_list_keyboard(is_running: bool = False) -> InlineKeyboardMarkup:
    """Клавиатура списка автобродкастов"""
    keyboard = []
    
    # Кнопка запуска/остановки рассылки
    if is_running:
        keyboard.append([InlineKeyboardButton("🔴 Stop Broadcast", callback_data="broadcast_stop")])
    else:
        keyboard.append([InlineKeyboardButton("🟢 Start Broadcast", callback_data="broadcast_start")])
    
    keyboard.append([InlineKeyboardButton("➕ Add Text", callback_data="autobc_add")])
    
    # Показываем список текстов
    for broadcast in auto_broadcasts_list:
        bc_id = broadcast['id']
        status_emoji = "🟢" if broadcast.get('enabled', False) else "🔴"
        interval_str = format_interval(broadcast.get('interval_seconds', 3600))
        button_text = f"{status_emoji} {bc_id}. ({interval_str})"
        keyboard.append([InlineKeyboardButton(button_text, callback_data=f"autobc_view_{bc_id}")])
    
    keyboard.append([InlineKeyboardButton("◀️ Back", callback_data="admin_broadcasts")])
    return InlineKeyboardMarkup(keyboard)


def build_broadcast_item_keyboard(bc_id: int) -> InlineKeyboardMarkup:
    """Клавиатура управления конкретным бродкастом"""
    broadcast = next((b for b in auto_broadcasts_list if b['id'] == bc_id), None)
    if not broadcast:
        keyboard = [[InlineKeyboardButton("◀️ Back", callback_data="auto_broadcasts")]]
        return InlineKeyboardMarkup(keyboard)
    
    keyboard = []
    
    # Кнопка включения/выключения
    toggle_text = "🛑 Disable" if broadcast.get('enabled', False) else "🟢 Enable"
    keyboard.append([InlineKeyboardButton(toggle_text, callback_data=f"autobc_toggle_{bc_id}")])
    
    # Кнопки изменения и удаления
    keyboard.append([
        InlineKeyboardButton("✏️ Edit", callback_data=f"autobc_edit_{bc_id}"),
        InlineKeyboardButton("🗑 Delete", callback_data=f"autobc_delete_{bc_id}")
    ])
    
    keyboard.append([InlineKeyboardButton("◀️ Back", callback_data="auto_broadcasts")])
    return InlineKeyboardMarkup(keyboard)


# ==================== ОТПРАВКА БРОДКАСТОВ ====================

async def send_broadcast_to_all(bot, text: str, photo_id: str | None = None) -> int:
    """Отправить бродкаст всем пользователям и админам"""
    import aiosqlite
    
    # Получаем всех пользователей, исключая забаненных
    async with aiosqlite.connect(db.db_path) as conn:
        async with conn.execute('''
            SELECT DISTINCT u.telegram_id 
            FROM users u
            LEFT JOIN bans b ON (u.user_id = b.user_id OR u.telegram_id = b.telegram_id) 
                AND b.is_active = 1 
                AND (b.expires_at IS NULL OR b.expires_at > CURRENT_TIMESTAMP)
            WHERE b.ban_id IS NULL
        ''') as cursor:
            users = await cursor.fetchall()
    
    sent = 0
    # Собираем всех получателей: обычные пользователи + админы
    user_ids = set()
    
    # Добавляем обычных пользователей (используем telegram_id для отправки)
    for (telegram_id,) in users:
        user_ids.add(telegram_id)
    
    # Добавляем админов в список получателей
    for admin_id in ADMIN_IDS:
        user_ids.add(admin_id)
    
    # Отправляем всем
    for user_id in user_ids:
        try:
            if photo_id:
                await bot.send_photo(user_id, photo_id, caption=text, parse_mode=ParseMode.HTML)
            else:
                await bot.send_message(user_id, text, parse_mode=ParseMode.HTML)
            sent += 1
        except Exception as e:
            logger.debug(f"Auto broadcast send failed for {user_id}: {e}")
            continue
    return sent


# ==================== ФОНОВЫЙ ВОРКЕР ====================

async def auto_broadcast_worker(application):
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
                bot = application.bot
                sent = await send_broadcast_to_all(bot, broadcast.get('text', ""), broadcast.get('photo_id'))
                broadcast['last_sent'] = datetime.utcnow().isoformat()
                await save_auto_broadcasts()
                logger.info(f"Auto broadcast #{broadcast['id']} sent to {sent} users")
                
                # Ждем указанный delay перед следующим сообщением
                interval_seconds = broadcast.get('interval_seconds', 3600)
                await asyncio.sleep(interval_seconds)
                
        except Exception as e:
            logger.error("Auto broadcast worker error", exc_info=True)
        await asyncio.sleep(1)


# ==================== ОБРАБОТЧИКИ ====================

async def admin_broadcasts_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Меню бродкастов"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        "📢 <b>Broadcast Management</b>",
        reply_markup=build_auto_broadcast_keyboard(),
        parse_mode=ParseMode.HTML
    )


async def auto_broadcasts_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Меню автобродкастов"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    # Проверяем статус рассылки
    broadcast_running = await db.get_setting("broadcast_running", "false")
    is_running = broadcast_running == "true"
    
    await query.edit_message_text(
        build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(is_running),
        parse_mode=ParseMode.HTML
    )


async def create_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Создание бродкаста - выбор цели"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        "📢 <b>Create Broadcast</b>\n\nSelect target:",
        reply_markup=build_broadcast_target_keyboard(),
        parse_mode=ParseMode.HTML
    )


async def broadcast_select_target(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка выбора цели бродкаста"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    if query.data == "broadcast_target_all":
        context.user_data['broadcast_target'] = 'all'
        await query.edit_message_text(
            "📢 <b>Create Broadcast</b>\n\nEnter broadcast text (can include photo):",
            parse_mode=ParseMode.HTML
        )
        return WAITING_BROADCAST
    elif query.data == "broadcast_target_user":
        context.user_data['broadcast_target'] = 'user'
        await query.edit_message_text(
            "👤 <b>Broadcast for User</b>\n\nSend: Telegram ID",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back", callback_data="create_broadcast")]
            ]),
            parse_mode=ParseMode.HTML
        )
        return WAITING_BROADCAST_USERNAME


async def broadcast_enter_username(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка ввода Telegram ID для бродкаста"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    search_term = update.message.text.strip()
    
    # Only search by Telegram ID
    if not search_term.isdigit():
        await update.message.reply_text(
            "❌ <b>Неверный формат!</b>\n\n"
            "Send: Telegram ID (number)",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back", callback_data="create_broadcast")]
            ]),
            parse_mode=ParseMode.HTML
        )
        return WAITING_BROADCAST_USERNAME
    
    telegram_id = int(search_term)
    user = await db.get_user_by_telegram_id(telegram_id)
    
    if not user:
        await update.message.reply_text(
            "❌ <b>Пользователь не найден!</b>\n\n"
            "Send: Telegram ID",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back", callback_data="create_broadcast")]
            ]),
            parse_mode=ParseMode.HTML
        )
        return WAITING_BROADCAST_USERNAME
    
    # Try to get actual Telegram username
    telegram_username = "none"
    try:
        chat = await context.bot.get_chat(telegram_id)
        if chat.username:
            telegram_username = chat.username
        elif chat.first_name:
            telegram_username = chat.first_name
    except Exception:
        telegram_username = user.get('username', 'none')
    
    # Убеждаемся, что broadcast_target установлен в 'user'
    context.user_data['broadcast_target'] = 'user'
    context.user_data['broadcast_target_username'] = telegram_username
    context.user_data['broadcast_target_user_id'] = user['user_id']
    context.user_data['broadcast_target_telegram_id'] = user['telegram_id']
    
    logger.info(f"User found for broadcast: {telegram_username} (ID: {telegram_id}), broadcast_target set to 'user'")
    
    await update.message.reply_text(
        f"✅ <b>Пользователь найден:</b> {telegram_username} (ID: {telegram_id})\n\n"
        "Enter broadcast text (can include photo):",
        parse_mode=ParseMode.HTML
    )
    return WAITING_BROADCAST


async def autobc_add_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Добавление нового автобродкаста"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    # Добавляем inline кнопку для отмены
    cancel_kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Cancel", callback_data="autobc_cancel")]
    ])
    
    await query.edit_message_text(
        "➕ <b>Add Text</b>\n\n"
        "Enter time in format:\n"
        "• 30s - 30 секунд\n"
        "• 30m - 30 минут\n"
        "• 2h - 2 часа\n"
        "• 1d - 1 день\n\n"
        "Or send 'cancel' to abort",
        parse_mode=ParseMode.HTML,
        reply_markup=cancel_kb
    )
    return WAITING_AUTO_BC_INTERVAL


async def autobc_set_interval(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Установка интервала для нового бродкаста"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    text = update.message.text.strip().lower()
    if text == 'cancel':
        context.user_data.pop('autobc_interval', None)
        context.user_data.pop('autobc_interval_str', None)
        
        # Возвращаемся в меню списка автобродкастов
        broadcast_running = await db.get_setting("broadcast_running", "false")
        is_running = broadcast_running == "true"
        
        await update.message.reply_text(
            "❌ Добавление отменено\n\n" + build_auto_broadcast_text(),
            reply_markup=build_auto_broadcast_list_keyboard(is_running),
            parse_mode=ParseMode.HTML
        )
        return ConversationHandler.END
    
    # Проверяем формат
    if not re.match(r'^\d+[smhd]$', text):
        await update.message.reply_text("❌ Invalid format. Use: 30s, 30m, 2h, 1d")
        return WAITING_AUTO_BC_INTERVAL
    
    interval_seconds = parse_interval(text)
    context.user_data['autobc_interval'] = interval_seconds
    context.user_data['autobc_interval_str'] = text
    
    # Добавляем кнопку отмены
    cancel_kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Cancel", callback_data="autobc_cancel")]
    ])
    
    await update.message.reply_text(
        "✅ Interval set\n\n"
        "Now send text for broadcast (can include photo):",
        parse_mode=ParseMode.HTML,
        reply_markup=cancel_kb
    )
    return WAITING_AUTO_BC_TEXT


async def autobc_set_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Установка текста для нового бродкаста"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    interval_seconds = context.user_data.get('autobc_interval', 3600)
    
    text = update.message.text or update.message.caption or ""
    photo_id = None
    
    if update.message.photo:
        photo_id = update.message.photo[-1].file_id
    
    if not text.strip() and not photo_id:
        await update.message.reply_text("❌ Send text or photo")
        return WAITING_AUTO_BC_TEXT
    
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
    
    # Очищаем данные
    context.user_data.pop('autobc_interval', None)
    context.user_data.pop('autobc_interval_str', None)
    
    # Возвращаемся в меню списка автобродкастов
    broadcast_running = await db.get_setting("broadcast_running", "false")
    is_running = broadcast_running == "true"
    
    success_msg = (
        f"✅ Auto broadcast #{new_id} created!\n"
        f"Interval: {format_interval(interval_seconds)}\n"
        f"Status: 🔴 Disabled\n\n"
    )
    
    await update.message.reply_text(
        success_msg + build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(is_running),
        parse_mode=ParseMode.HTML
    )
    return ConversationHandler.END


async def autobc_view_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Просмотр конкретного автобродкаста"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    bc_id = int(query.data.split("_")[-1])
    broadcast = next((b for b in auto_broadcasts_list if b['id'] == bc_id), None)
    
    if not broadcast:
        await query.answer("❌ Broadcast not found", show_alert=True)
        return
    
    status = "🟢 Enabled" if broadcast.get('enabled', False) else "🔴 Disabled"
    interval_str = format_interval(broadcast.get('interval_seconds', 3600))
    
    text = f"📝 <b>Auto Broadcast #{bc_id}</b>\n\n"
    text += f"<b>Status:</b> {status}\n"
    text += f"<b>Interval:</b> {interval_str}\n"
    text += f"<b>Last sent:</b> {format_last_sent(broadcast.get('last_sent'))}\n\n"
    
    broadcast_text = broadcast.get('text', '')
    if broadcast_text.strip():
        preview = broadcast_text.strip()
        if len(preview) > 500:
            preview = preview[:500] + "..."
        text += f"<b>Text:</b>\n{preview}\n"
    
    if broadcast.get('photo_id'):
        text += "📷 Прикреплено фото\n"
    
    await query.edit_message_text(
        text,
        reply_markup=build_broadcast_item_keyboard(bc_id),
        parse_mode=ParseMode.HTML
    )


async def autobc_toggle_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Включение/выключение конкретного бродкаста"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    bc_id = int(query.data.split("_")[-1])
    broadcast = next((b for b in auto_broadcasts_list if b['id'] == bc_id), None)
    
    if not broadcast:
        await query.answer("❌ Broadcast not found", show_alert=True)
        return
    
    broadcast['enabled'] = not broadcast.get('enabled', False)
    await save_auto_broadcasts()
    
    status_text = "enabled" if broadcast['enabled'] else "disabled"
    await query.answer(f"✅ Broadcast #{bc_id} {status_text}")
    
    # Обновляем отображение
    status = "🟢 Enabled" if broadcast['enabled'] else "🔴 Disabled"
    interval_str = format_interval(broadcast.get('interval_seconds', 3600))
    
    text = f"📝 <b>Auto Broadcast #{bc_id}</b>\n\n"
    text += f"<b>Status:</b> {status}\n"
    text += f"<b>Interval:</b> {interval_str}\n"
    text += f"<b>Last sent:</b> {format_last_sent(broadcast.get('last_sent'))}\n\n"
    
    broadcast_text = broadcast.get('text', '')
    if broadcast_text.strip():
        preview = broadcast_text.strip()
        if len(preview) > 500:
            preview = preview[:500] + "..."
        text += f"<b>Text:</b>\n{preview}\n"
    
    if broadcast.get('photo_id'):
        text += "📷 Прикреплено фото\n"
    
    await query.edit_message_text(
        text,
        reply_markup=build_broadcast_item_keyboard(bc_id),
        parse_mode=ParseMode.HTML
    )


async def autobc_delete_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Удаление автобродкаста"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    bc_id = int(query.data.split("_")[-1])
    
    global auto_broadcasts_list
    auto_broadcasts_list = [b for b in auto_broadcasts_list if b['id'] != bc_id]
    await save_auto_broadcasts()
    
    await query.answer(f"✅ Broadcast #{bc_id} deleted")
    
    # Возвращаемся к списку
    broadcast_running = await db.get_setting("broadcast_running", "false")
    is_running = broadcast_running == "true"
    
    await query.edit_message_text(
        build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(is_running),
        parse_mode=ParseMode.HTML
    )


async def autobc_edit_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Редактирование автобродкаста"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    bc_id = int(query.data.split("_")[-1])
    broadcast = next((b for b in auto_broadcasts_list if b['id'] == bc_id), None)
    
    if not broadcast:
        await query.answer("❌ Broadcast not found", show_alert=True)
        return
    
    context.user_data['autobc_edit_id'] = bc_id
    
    # Добавляем кнопку отмены
    cancel_kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Cancel", callback_data=f"autobc_view_{bc_id}")]
    ])
    
    await query.edit_message_text(
        f"✏️ <b>Edit Broadcast #{bc_id}</b>\n\n"
        "Send new text (can include photo):",
        parse_mode=ParseMode.HTML,
        reply_markup=cancel_kb
    )
    return WAITING_AUTO_BC_EDIT_TEXT


async def autobc_edit_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Сохранение отредактированного текста"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    bc_id = context.user_data.get('autobc_edit_id')
    
    broadcast = next((b for b in auto_broadcasts_list if b['id'] == bc_id), None)
    if not broadcast:
        await update.message.reply_text("❌ Broadcast not found")
        context.user_data.pop('autobc_edit_id', None)
        return ConversationHandler.END
    
    text = update.message.text or update.message.caption or ""
    photo_id = None
    
    if update.message.photo:
        photo_id = update.message.photo[-1].file_id
    
    broadcast['text'] = text
    broadcast['photo_id'] = photo_id
    
    await save_auto_broadcasts()
    context.user_data.pop('autobc_edit_id', None)
    
    # Возвращаемся в меню списка автобродкастов
    broadcast_running = await db.get_setting("broadcast_running", "false")
    is_running = broadcast_running == "true"
    
    await update.message.reply_text(
        f"✅ Broadcast #{bc_id} updated!\n\n" + build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(is_running),
        parse_mode=ParseMode.HTML
    )
    return ConversationHandler.END


async def autobc_cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена создания/редактирования автобродкаста"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    # Очищаем данные
    context.user_data.pop('autobc_interval', None)
    context.user_data.pop('autobc_interval_str', None)
    context.user_data.pop('autobc_edit_id', None)
    
    # Возвращаемся в меню списка автобродкастов
    broadcast_running = await db.get_setting("broadcast_running", "false")
    is_running = broadcast_running == "true"
    
    await query.edit_message_text(
        "❌ Отменено\n\n" + build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(is_running),
        parse_mode=ParseMode.HTML
    )
    return ConversationHandler.END


async def broadcast_start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Запуск циклической рассылки"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    # Проверяем, есть ли включенные бродкасты
    enabled_broadcasts = [b for b in auto_broadcasts_list if b.get('enabled', False)]
    if not enabled_broadcasts:
        await query.answer("❌ No enabled broadcasts!", show_alert=True)
        return
    
    # Запускаем рассылку
    await db.set_setting("broadcast_running", "true")
    await query.answer("✅ Broadcast started!")
    
    # Обновляем отображение
    await query.edit_message_text(
        build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(True),
        parse_mode=ParseMode.HTML
    )


async def broadcast_stop_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Остановка циклической рассылки"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    # Останавливаем рассылку
    await db.set_setting("broadcast_running", "false")
    await query.answer("✅ Broadcast stopped!")
    
    # Обновляем отображение
    await query.edit_message_text(
        build_auto_broadcast_text(),
        reply_markup=build_auto_broadcast_list_keyboard(False),
        parse_mode=ParseMode.HTML
    )


async def process_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка обычного бродкаста (не автобродкаста)"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    text = update.message.text or update.message.caption or ""
    photo_id = None
    
    if update.message.photo:
        photo_id = update.message.photo[-1].file_id
    
    if not text.strip() and not photo_id:
        await update.message.reply_text("❌ Send text or photo for broadcast.")
        return WAITING_BROADCAST
    
    # Проверяем цель бродкаста
    target = context.user_data.get('broadcast_target', 'all')
    logger.info(f"process_broadcast: target={target}, user_data keys: {list(context.user_data.keys())}")
    
    if target == 'user':
        # Отправляем только одному пользователю
        telegram_id = context.user_data.get('broadcast_target_telegram_id')
        if not telegram_id:
            await update.message.reply_text("❌ Error: user not specified for broadcast.")
            return ConversationHandler.END
        
        try:
            if photo_id:
                await context.bot.send_photo(telegram_id, photo_id, caption=text, parse_mode=ParseMode.HTML)
            else:
                await context.bot.send_message(telegram_id, text, parse_mode=ParseMode.HTML)
            
            username = context.user_data.get('broadcast_target_username', 'пользователю')
            logger.info(f"Broadcast sent to single user: {username} (ID: {telegram_id})")
            await update.message.reply_text(f"✅ Broadcast sent to user {username} (ID: {telegram_id})")
        except Exception as e:
            logger.error(f"Failed to send broadcast to user {telegram_id}: {e}")
            await update.message.reply_text(f"❌ Failed to send broadcast to user {telegram_id}.")
    else:
        # Отправляем всем
        sent = await send_broadcast_to_all(context.bot, text, photo_id)
        await update.message.reply_text(f"✅ Broadcast sent to {sent} users")
    
    # Очищаем данные
    context.user_data.pop('broadcast_target', None)
    context.user_data.pop('broadcast_target_username', None)
    context.user_data.pop('broadcast_target_user_id', None)
    context.user_data.pop('broadcast_target_telegram_id', None)
    
    return ConversationHandler.END


# ==================== ИНИЦИАЛИЗАЦИЯ ====================

async def init_broadcasts(application):
    """Инициализация системы бродкастов"""
    global auto_broadcast_task
    
    # Загружаем сохраненные бродкасты
    await load_auto_broadcasts()
    
    # Запускаем фоновый воркер
    auto_broadcast_task = asyncio.create_task(auto_broadcast_worker(application))
    
    logger.info("Система бродкастов инициализирована")

