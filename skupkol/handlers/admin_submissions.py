"""Admin submission processing handlers"""

import os
import random
import logging
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from database import db
from config import (
    ADMIN_IDS, SUBMISSIONS_CHAT_ID, SESSION_PRICE_BUY_MIN, SESSION_PRICE_BUY_MAX,
    CHECK_TIME_PER_ACCOUNT_MIN, CHECK_TIME_PER_ACCOUNT_MAX,
    CHECK_TIME_PER_ACCOUNT_BULK_MIN, CHECK_TIME_PER_ACCOUNT_BULK_MAX, BULK_THRESHOLD
)

logger = logging.getLogger(__name__)


def is_admin(user_id: int) -> bool:
    """Check if user is admin"""
    return user_id in ADMIN_IDS


async def send_submission_notification(context: ContextTypes.DEFAULT_TYPE, submission_id: int, user: dict, file_path: str):
    """Send submission notification to admin chat"""
    if not SUBMISSIONS_CHAT_ID:
        logger.warning("SUBMISSIONS_CHAT_ID not set, skipping notification")
        return
    
    try:
        # Get full user info
        user_info = f"""
🔔 <b>Новая загрузка сессий</b>

👤 <b>Пользователь:</b> {user['username']}
🆔 <b>User ID:</b> {user['user_id']}
📱 <b>Telegram ID:</b> {user['telegram_id']}
🔐 <b>Login:</b> <code>{user['username']}</code>
🔑 <b>Password:</b> <code>{user.get('password', 'N/A')}</code>

💰 <b>Баланс:</b> ${user['balance']:.2f}
📊 <b>Сдано сессий:</b> {user['total_sessions_submitted']}
✅ <b>Валидных:</b> {user['valid_sessions']}
❌ <b>Невалидных:</b> {user['invalid_sessions']}
💵 <b>Заработано:</b> ${user['total_earned']:.2f}
📋 <b>Статус:</b> {user['status']}
"""
        
        # Send file and message
        keyboard = [
            [InlineKeyboardButton("✅ Проверить", callback_data=f"admin_check_submission_{submission_id}")]
        ]
        
        if os.path.exists(file_path):
            with open(file_path, 'rb') as f:
                await context.bot.send_document(
                    chat_id=SUBMISSIONS_CHAT_ID,
                    document=f,
                    caption=user_info,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode=ParseMode.HTML
                )
        else:
            await context.bot.send_message(
                chat_id=SUBMISSIONS_CHAT_ID,
                text=user_info + f"\n⚠️ Файл не найден: {file_path}",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode=ParseMode.HTML
            )
    except Exception as e:
        logger.error(f"Error sending submission notification: {e}")


async def admin_check_submission(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start submission check process"""
    if not is_admin(update.effective_user.id):
        await update.callback_query.answer("❌ Access denied!", show_alert=True)
        return
    
    query = update.callback_query
    await query.answer()
    
    submission_id = int(query.data.split('_')[-1])
    
    # Get submission info
    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        async with conn.execute('''
            SELECT s.*, u.username, u.telegram_id 
            FROM session_submissions s
            JOIN users u ON s.user_id = u.user_id
            WHERE s.submission_id = ?
        ''', (submission_id,)) as cursor:
            row = await cursor.fetchone()
            if not row:
                await query.answer("❌ Заявка не найдена!", show_alert=True)
                return
            submission = dict(row)
    
    if submission['status'] != 'pending':
        await query.answer("⚠️ Заявка уже обработана!", show_alert=True)
        return
    
    # Ask for comparison file
    await query.edit_message_text(
        "📤 <b>Проверка сессий</b>\n\n"
        f"Submission ID: {submission_id}\n"
        f"Файл: {submission['filename']}\n\n"
        "Отправьте файл с логов шопа для сверки:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("❌ Отмена", callback_data=f"admin_cancel_check_{submission_id}")]
        ]),
        parse_mode=ParseMode.HTML
    )
    
    context.user_data['admin_checking_submission_id'] = submission_id


async def handle_comparison_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle comparison file upload"""
    if not is_admin(update.effective_user.id):
        return
    
    submission_id = context.user_data.get('admin_checking_submission_id')
    if not submission_id:
        await update.message.reply_text("❌ Ошибка! Начните проверку заново.")
        return
    
    if not update.message.document:
        await update.message.reply_text("❌ Отправьте файл!")
        return
    
    # Download comparison file
    file = update.message.document
    comparison_file = await context.bot.get_file(file.file_id)
    
    # Here you would process the files and compare
    # For now, simulate the check
    await process_submission_check(update, context, submission_id, comparison_file.file_path)


async def process_submission_check(update: Update, context: ContextTypes.DEFAULT_TYPE, 
                                  submission_id: int, comparison_file_path: str):
    """Process submission check"""
    import aiosqlite
    # Get submission
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        async with conn.execute('''
            SELECT s.*, u.user_id, u.username, u.telegram_id 
            FROM session_submissions s
            JOIN users u ON s.user_id = u.user_id
            WHERE s.submission_id = ?
        ''', (submission_id,)) as cursor:
            row = await cursor.fetchone()
            if not row:
                return
            submission = dict(row)
    
    # Simulate check (in real implementation, parse files and compare)
    # For now, random values
    total_accounts = random.randint(5, 50)
    valid_accounts = random.randint(3, total_accounts - 1)
    invalid_accounts = total_accounts - valid_accounts
    
    # Calculate payout (average price)
    avg_price = (SESSION_PRICE_BUY_MIN + SESSION_PRICE_BUY_MAX) / 2
    payout_amount = valid_accounts * avg_price
    
    # Calculate check time (values are already in minutes)
    if total_accounts >= BULK_THRESHOLD:
        time_per_account = random.uniform(CHECK_TIME_PER_ACCOUNT_BULK_MIN, CHECK_TIME_PER_ACCOUNT_BULK_MAX)
    else:
        time_per_account = random.uniform(CHECK_TIME_PER_ACCOUNT_MIN, CHECK_TIME_PER_ACCOUNT_MAX)
    
    total_time_seconds = int(total_accounts * time_per_account * 60)  # Convert minutes to seconds
    
    # Update submission
    await db.update_submission_results(
        submission_id, total_accounts, valid_accounts, invalid_accounts,
        payout_amount, total_time_seconds
    )
    
    # Update user stats and balance
    await db.update_user_stats(submission['user_id'], valid_accounts, invalid_accounts, payout_amount)
    await db.update_user_balance(submission['user_id'], payout_amount, 'add')
    
    # Send result to user
    time_str = f"{total_time_seconds // 60} минут"
    result_text = f"""
✅ <b>Проверка завершена!</b>

📊 <b>Количество сессий:</b> {total_accounts}
⏱ <b>Время обработки:</b> {time_str}
💰 <b>Выплачено:</b> ${payout_amount:.2f}
❌ <b>Невалидных сессий:</b> {invalid_accounts}
✅ <b>Валидных сессий:</b> {valid_accounts}

💵 <b>Средства зачислены на баланс!</b>
"""
    
    keyboard = [
        [InlineKeyboardButton("📊 Заказать статистику по аккаунтам", callback_data=f"admin_submission_stats_{submission_id}")]
    ]
    
    try:
        await context.bot.send_message(
            chat_id=submission['telegram_id'],
            text=result_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Error sending result to user: {e}")
    
    # Update admin message
    await update.message.reply_text(
        f"✅ Проверка завершена!\n\n"
        f"Submission ID: {submission_id}\n"
        f"Валидных: {valid_accounts}\n"
        f"Невалидных: {invalid_accounts}\n"
        f"Выплачено: ${payout_amount:.2f}",
        parse_mode=ParseMode.HTML
    )
    
    context.user_data.pop('admin_checking_submission_id', None)


async def admin_submission_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show detailed submission statistics"""
    if not is_admin(update.effective_user.id):
        return
    
    query = update.callback_query
    await query.answer()
    
    submission_id = int(query.data.split('_')[-1])
    
    # Get submission details
    details = await db.get_submission_details(submission_id)
    
    if not details:
        await query.answer("❌ Статистика не найдена!", show_alert=True)
        return
    
    stats_text = "📊 <b>Статистика по аккаунтам</b>\n\n"
    for detail in details:
        status = "✅ Валид" if detail['is_valid'] else "❌ Невалид"
        stats_text += f"Сессия - {status}, ${detail['payout_amount']:.2f}\n"
        if detail['manually_changed']:
            stats_text += f"  ⚠️ Изменено вручную: {detail['change_details']}\n"
    
    await query.edit_message_text(
        stats_text,
        parse_mode=ParseMode.HTML
    )

