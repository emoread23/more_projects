"""Admin panel handlers"""

import os
import random
import logging
from datetime import datetime, timedelta
from typing import Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, CallbackQueryHandler, MessageHandler, filters
from telegram.constants import ParseMode

from database import db
from config import (
    ADMIN_IDS, SUBMISSIONS_CHAT_ID, WITHDRAWALS_CHAT_ID, LOGS_CHAT_ID,
    DAILY_SESSION_LIMIT, SESSION_PRICE_BUY_MIN, SESSION_PRICE_BUY_MAX,
    SESSION_PRICE_MIN, CHECK_TIME_PER_ACCOUNT_MIN, CHECK_TIME_PER_ACCOUNT_MAX,
    CHECK_TIME_PER_ACCOUNT_BULK_MIN, CHECK_TIME_PER_ACCOUNT_BULK_MAX,
    MIN_WITHDRAWAL_AMOUNT, WITHDRAWAL_TIME_HOURS
)
from keyboards import main_menu_keyboard
from handlers.profile import get_display_balance
import aiosqlite

logger = logging.getLogger(__name__)

# Conversation states for admin
ADMIN_MAIN, ADMIN_SELECT_USER, ADMIN_EDIT_USER, ADMIN_BAN_USER, ADMIN_FREEZE_USER = range(5)
ADMIN_BROADCAST, ADMIN_EDIT_FIELD, ADMIN_SET_BAN_REASON, ADMIN_SET_FREEZE_REASON = range(5, 9)
ADMIN_SETTINGS_MAIN, ADMIN_SETTINGS_EDIT, ADMIN_SETTINGS_SELECT_TARGET, ADMIN_SETTINGS_ENTER_USERNAME = range(9, 13)


def is_admin(user_id: int) -> bool:
    """Check if user is admin"""
    return user_id in ADMIN_IDS


async def check_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Check if user is admin"""
    user_id = update.effective_user.id
    if not is_admin(user_id):
        if update.callback_query:
            await update.callback_query.answer("❌ Access denied!", show_alert=True)
        else:
            await update.message.reply_text("❌ Access denied!")
        return False
    return True


def admin_main_keyboard():
    """Main admin panel keyboard"""
    keyboard = [
        [InlineKeyboardButton("👥 User Management", callback_data="admin_users")],
        [InlineKeyboardButton("📢 Broadcasts", callback_data="admin_broadcasts")],
        [InlineKeyboardButton("📊 Statistics", callback_data="admin_stats")],
        [InlineKeyboardButton("⚙️ Settings", callback_data="admin_settings")],
    ]
    return InlineKeyboardMarkup(keyboard)


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show admin panel"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    # Clear any active conversation state
    context.user_data.clear()
    
    query = update.callback_query
    if query:
        await query.answer()
        try:
            await query.edit_message_text(
                "🔐 <b>Admin Panel</b>\n\nSelect action:",
                reply_markup=admin_main_keyboard(),
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            logger.error(f"Error editing message in admin_panel: {e}")
            # If message has a file, try to edit caption instead
            try:
                await query.edit_message_caption(
                    caption="🔐 <b>Admin Panel</b>\n\nSelect action:",
                    reply_markup=admin_main_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            except Exception as e2:
                logger.error(f"Error editing caption in admin_panel: {e2}")
                # Fallback: send new message
                await query.message.reply_text(
                    "🔐 <b>Admin Panel</b>\n\nSelect action:",
                    reply_markup=admin_main_keyboard(),
                    parse_mode=ParseMode.HTML
                )
    else:
        await update.message.reply_text(
            "🔐 <b>Admin Panel</b>\n\nSelect action:",
            reply_markup=admin_main_keyboard(),
            parse_mode=ParseMode.HTML
        )
    
    return ConversationHandler.END


async def admin_users_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """User management menu"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton("🔍 Find User", callback_data="admin_find_user")],
        [InlineKeyboardButton("🔙 Back", callback_data="admin_main_menu")]
    ]
    
    await query.edit_message_text(
        "👥 <b>User Management</b>\n\nSelect action:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )


async def admin_find_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Find user by username or Telegram ID"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        "🔍 <b>Find User</b>\n\n"
        "Отправьте Telegram ID:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="admin_users")]]),
        parse_mode=ParseMode.HTML
    )
    
    return ADMIN_SELECT_USER


async def handle_find_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle user search input"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    try:
        search_term = update.message.text.strip()
        user = None
        
        # Only search by Telegram ID
        if search_term.isdigit():
            telegram_id = int(search_term)
            user = await db.get_user_by_telegram_id(telegram_id)
        
        if not user:
            await update.message.reply_text(
                "❌ <b>User not found!</b>\n\n"
                "Отправьте: Telegram ID",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="admin_users")]]),
                parse_mode=ParseMode.HTML
            )
            return ADMIN_SELECT_USER  # Stay in conversation to allow retry
        
        # Show user info and actions
        await show_user_actions(update, context, user)
        return ConversationHandler.END
        
    except Exception as e:
        logger.error(f"Error in handle_find_user: {e}", exc_info=True)
        await update.message.reply_text(
            "❌ <b>Search error!</b>\n\nTry again.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="admin_users")]]),
            parse_mode=ParseMode.HTML
        )
        return ADMIN_SELECT_USER


async def show_user_actions(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict):
    """Show user info and action buttons"""
    # Save user_id in context for potential edits
    context.user_data['admin_editing_user_id'] = user['user_id']
    
    # Check if banned or frozen
    is_banned = await db.is_user_banned(user_id=user['user_id'])
    is_frozen = await db.is_user_frozen(user['user_id'])
    
    status_text = ""
    if is_banned:
        status_text += "🚫 <b>Banned</b>\n"
    if is_frozen:
        status_text += "❄️ <b>Frozen</b>\n"
    
    # Get daily limit
    today = datetime.now().strftime('%Y-%m-%d')
    daily_limit = await db.get_daily_limit(user['user_id'], today)
    submitted_today = daily_limit.get('sessions_submitted', 0)
    
    # Get withdrawal history count
    withdrawals = await db.get_user_withdrawals(user['user_id'])
    withdrawal_count = len(withdrawals)
    
    # Get submission history count
    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        async with conn.execute('''
            SELECT COUNT(*) as count FROM session_submissions WHERE user_id = ?
        ''', (user['user_id'],)) as cursor:
            row = await cursor.fetchone()
            submission_count = row['count'] if row else 0
    
    # Try to get actual Telegram username and ID
    telegram_username = "none"
    telegram_id = user['telegram_id']
    
    try:
        chat = await context.bot.get_chat(user['telegram_id'])
        if chat.username:
            telegram_username = chat.username
        elif chat.first_name:
            telegram_username = chat.first_name
    except Exception as e:
        logger.debug(f"Could not get Telegram info for user {user['telegram_id']}: {e}")
        # Use data from database as fallback
        telegram_username = user.get('username', 'none')
    
    # Display referral threshold info
    referral_threshold = user.get('referral_min_sessions')
    referral_threshold_text = f"🔢 <b>Referral Threshold:</b> {referral_threshold if referral_threshold else '300 (default)'}\n"
    
    # Calculate display balance
    display_balance = get_display_balance(user['balance'], user.get('balance_on_withdrawal', 0))
    
    user_info = f"""
👤 <b>User Information</b>

🆔 <b>User ID:</b> {telegram_id}
👤 <b>Username:</b> {telegram_username}
💰 <b>Balance:</b> ${display_balance:.2f}
💸 <b>On Withdrawal:</b> ${user['balance_on_withdrawal']:.2f}
📊 <b>Total Sessions:</b> {user['total_sessions_submitted']}
📊 <b>Submitted today:</b> {submitted_today} из 25
✅ <b>Valid:</b> {user['valid_sessions']}
❌ <b>Invalid:</b> {user['invalid_sessions']}
💵 <b>Earned:</b> ${user['total_earned']:.2f}
📋 <b>Status:</b> {user['status']}
🎁 <b>Referral:</b> {'Enabled' if user.get('referral_enabled') else 'Disabled'}
{referral_threshold_text}📜 <b>Upload History:</b> {submission_count}
💸 <b>Withdrawal History:</b> {withdrawal_count}
📅 <b>Created:</b> {user['created_at']}

{status_text}
"""
    
    keyboard = [
        [InlineKeyboardButton("✏️ Edit Data", callback_data=f"admin_edit_user_{user['user_id']}")],
        [InlineKeyboardButton("🚫 Ban", callback_data=f"admin_ban_{user['user_id']}")],
        [InlineKeyboardButton("❄️ Freeze", callback_data=f"admin_freeze_{user['user_id']}")],
        [InlineKeyboardButton("🗑️ Delete Account", callback_data=f"admin_delete_{user['user_id']}")],
        [InlineKeyboardButton("🔙 Back", callback_data="admin_users")]
    ]
    
    if is_banned:
        keyboard.insert(2, [InlineKeyboardButton("✅ Unban", callback_data=f"admin_unban_{user['user_id']}")])
    if is_frozen:
        keyboard.insert(3, [InlineKeyboardButton("✅ Unfreeze", callback_data=f"admin_unfreeze_{user['user_id']}")])
    
    if update.message:
        await update.message.reply_text(
            user_info,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=ParseMode.HTML
        )
    else:
        await update.callback_query.edit_message_text(
            user_info,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=ParseMode.HTML
        )


# User action handlers
async def admin_edit_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Edit user data"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    user_id = int(query.data.split('_')[-1])
    user = await db.get_user_by_telegram_id(user_id) if user_id else None
    if not user:
        # Try by user_id
        async with aiosqlite.connect(db.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    user = dict(row)
    
    if not user:
        await query.answer("❌ User not found!", show_alert=True)
        return
    
    context.user_data['admin_editing_user_id'] = user_id
    
    # Get daily limit info
    today = datetime.now().strftime('%Y-%m-%d')
    daily_limit = await db.get_daily_limit(user['user_id'], today)
    submitted_today = daily_limit.get('sessions_submitted', 0)
    
    keyboard = [
        [InlineKeyboardButton("💰 Balance", callback_data=f"admin_set_field_balance")],
        [InlineKeyboardButton("💸 Balance on Withdrawal", callback_data=f"admin_set_field_balance_on_withdrawal")],
        [InlineKeyboardButton("📊 Total Sessions", callback_data=f"admin_set_field_total_sessions_submitted")],
        [InlineKeyboardButton("✅ Valid Sessions", callback_data=f"admin_set_field_valid_sessions")],
        [InlineKeyboardButton("❌ Invalid Sessions", callback_data=f"admin_set_field_invalid_sessions")],
        [InlineKeyboardButton("💵 Total Earned", callback_data=f"admin_set_field_total_earned")],
        [InlineKeyboardButton("📋 Status", callback_data=f"admin_set_field_status")],
        [InlineKeyboardButton("🔢 Referral Threshold", callback_data=f"admin_set_field_referral_min_sessions")],
        [InlineKeyboardButton("📅 Daily Limit", callback_data=f"admin_set_field_daily_limit")],
        [InlineKeyboardButton("🔙 Back", callback_data=f"admin_find_user_back_{user_id}")]
    ]
    
    await query.edit_message_text(
        f"✏️ <b>Edit User Data</b>\n\n"
        f"👤 {user['username']}\n\n"
        f"📊 Submitted today: {submitted_today} of {25}\n\n"
        f"Select field to edit:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )
    
    return ADMIN_EDIT_USER


async def admin_set_field(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set field value"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    # Extract field name: admin_set_field_FIELDNAME -> FIELDNAME
    field = query.data.replace('admin_set_field_', '')
    context.user_data['admin_editing_field'] = field
    
    # Make sure user_id is preserved in context
    user_id = context.user_data.get('admin_editing_user_id')
    if not user_id:
        logger.error(f"admin_set_field called without user_id in context! context.user_data keys: {list(context.user_data.keys())}")
        await query.edit_message_text(
            "❌ <b>Error!</b> Lost user ID. Try again.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="admin_users")]]),
            parse_mode=ParseMode.HTML
        )
        return ConversationHandler.END
    
    logger.info(f"admin_set_field: user_id={user_id}, field={field}, callback_data={query.data}")
    
    field_names = {
        'balance': 'Balance',
        'balance_on_withdrawal': 'Balance on Withdrawal',
        'total_sessions_submitted': 'Total Sessions',
        'valid_sessions': 'Valid Sessions',
        'invalid_sessions': 'Invalid Sessions',
        'total_earned': 'Total Earned',
        'status': 'Status (unverified/verified)',
        'referral_enabled': 'Referral (0/1 or yes/no)',
        'referral_min_sessions': 'Referral Threshold',
        'daily_limit': 'Daily Limit',
        'username': 'Username',
        'telegram_id': 'Telegram ID',
        'sessions': 'Valid Sessions'
    }
    
    field_hints = {
        'balance': 'Enter number (e.g.: 100.50)',
        'balance_on_withdrawal': 'Enter number (e.g.: 50.00)',
        'total_sessions_submitted': 'Enter integer',
        'valid_sessions': 'Enter integer',
        'invalid_sessions': 'Enter integer',
        'total_earned': 'Enter number (e.g.: 500.00)',
        'status': 'Enter: unverified or verified',
        'referral_enabled': 'Enter: 1/0, true/false, yes/no',
        'referral_min_sessions': 'Enter minimum valid sessions to unlock referral (e.g.: 300, or 0 to disable)',
        'daily_limit': 'Enter integer (0-25)',
        'username': 'Enter new username',
        'telegram_id': 'Enter Telegram ID (number)',
        'sessions': 'Enter integer (valid sessions)'
    }
    
    await query.edit_message_text(
        f"✏️ <b>Edit {field_names.get(field, field)}</b>\n\n"
        f"{field_hints.get(field, 'Enter new value:')}",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data=f"admin_find_user_back_{user_id}")]]),
        parse_mode=ParseMode.HTML
    )
    
    return ADMIN_EDIT_FIELD


async def handle_field_value(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle field value input"""
    logger.info(f"handle_field_value called by admin {update.effective_user.id}")
    
    if not await check_admin(update, context):
        logger.warning(f"Non-admin user {update.effective_user.id} tried to edit field")
        return ConversationHandler.END
    
    user_id = context.user_data.get('admin_editing_user_id')
    field = context.user_data.get('admin_editing_field')
    
    logger.info(f"Editing field {field} for user_id {user_id}, context.user_data keys: {list(context.user_data.keys())}")
    
    if not user_id or not field:
        logger.error(f"Missing user_id or field: user_id={user_id}, field={field}")
        await update.message.reply_text("❌ Error! Try again.")
        return ConversationHandler.END
    
    try:
        # Handle different field types
        if field == 'status':
            # Status is text
            value = update.message.text.strip()
            if value not in ['unverified', 'verified']:
                await update.message.reply_text(
                    "❌ Invalid status! Use: unverified or verified",
                    parse_mode=ParseMode.HTML
                )
                return ADMIN_EDIT_FIELD
        elif field == 'referral_enabled':
            # Boolean field
            text = update.message.text.strip().lower()
            value = 1 if text in ['1', 'true', 'yes', 'да', 'вкл'] else 0
        elif field == 'daily_limit':
            # Special handling for daily limit
            value = int(update.message.text.strip())
            today = datetime.now().strftime('%Y-%m-%d')
            # Update daily limit directly
            import aiosqlite
            async with aiosqlite.connect(db.db_path) as conn:
                await conn.execute('''
                    INSERT INTO daily_limits (user_id, date, sessions_submitted)
                    VALUES (?, ?, ?)
                    ON CONFLICT(user_id, date) 
                    DO UPDATE SET sessions_submitted = ?
                ''', (user_id, today, value, value))
                await conn.commit()
            
            await db.log_admin_action(
                update.effective_user.id,
                'edit_user_field',
                user_id,
                f"Changed daily_limit to {value}"
            )
            
            await update.message.reply_text(
                f"✅ Daily limit changed to <b>{value}</b>",
                parse_mode=ParseMode.HTML
            )
            context.user_data.pop('admin_editing_user_id', None)
            context.user_data.pop('admin_editing_field', None)
            return ConversationHandler.END
        elif field in ['balance', 'balance_on_withdrawal', 'total_earned']:
            # Real numbers
            try:
                value = float(update.message.text.strip())
                logger.info(f"Parsed {field} value: {value}")
            except ValueError as e:
                logger.error(f"Error parsing {field} value: {e}")
                await update.message.reply_text(
                    "❌ Invalid format! Enter number (e.g.: 100.50)",
                    parse_mode=ParseMode.HTML
                )
                return ADMIN_EDIT_FIELD
        elif field == 'telegram_id':
            # Integer
            value = int(update.message.text.strip())
        elif field == 'username':
            # Text field
            value = update.message.text.strip()
            # Check if username already exists
            existing_user = await db.get_user_by_username(value)
            if existing_user and existing_user['user_id'] != user_id:
                await update.message.reply_text(
                    "❌ This username is already taken!",
                    parse_mode=ParseMode.HTML
                )
                return ADMIN_EDIT_FIELD
        else:
            # Integer fields
            value = int(update.message.text.strip())
        
        # Map field names to database fields
        field_map = {
            'total_sessions': 'total_sessions_submitted',
            'total_sessions_submitted': 'total_sessions_submitted',
            'valid_sessions': 'valid_sessions',
            'invalid_sessions': 'invalid_sessions',
            'sessions': 'valid_sessions',  # Alias for valid_sessions
            'balance': 'balance',
            'balance_on_withdrawal': 'balance_on_withdrawal',
            'total_earned': 'total_earned',
            'status': 'status',
            'referral_enabled': 'referral_enabled',
            'referral_min_sessions': 'referral_min_sessions',
            'username': 'username',
            'telegram_id': 'telegram_id'
        }
        
        db_field = field_map.get(field, field)
        logger.info(f"Field mapping: field={field} -> db_field={db_field}, value={value}")
        
        # Get old value before update (for logging)
        old_value = None
        if field == 'balance':
            import aiosqlite
            async with aiosqlite.connect(db.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('SELECT balance FROM users WHERE user_id = ?', (user_id,)) as cursor:
                    row = await cursor.fetchone()
                    if row:
                        old_value = row['balance']
        
        # Special handling for username and telegram_id (they need unique constraint check)
        if field == 'username':
            success = await db.update_user_field(user_id, db_field, value)
        elif field == 'telegram_id':
            # Check if telegram_id already exists
            existing_user = await db.get_user_by_telegram_id(value)
            if existing_user and existing_user['user_id'] != user_id:
                await update.message.reply_text(
                    "❌ This Telegram ID is already in use!",
                    parse_mode=ParseMode.HTML
                )
                return ADMIN_EDIT_FIELD
            success = await db.update_user_field(user_id, db_field, value)
        else:
            success = await db.update_user_field(user_id, db_field, value)
        
        logger.info(f"Update result: success={success}, user_id={user_id}, field={db_field}, value={value}")
        
        if success:
            # Log admin action
            field_names_display = {
                'balance': 'Balance',
                'balance_on_withdrawal': 'Balance on Withdrawal',
                'total_sessions_submitted': 'Total Sessions',
                'valid_sessions': 'Valid Sessions',
                'invalid_sessions': 'Invalid Sessions',
                'total_earned': 'Total Earned',
                'status': 'Status',
                'referral_enabled': 'Referral',
                'referral_min_sessions': 'Referral Threshold',
                'username': 'Username',
                'telegram_id': 'Telegram ID',
                'sessions': 'Valid Sessions'
            }
            
            # Log admin action
            field_display = field_names_display.get(field, field)
            await db.log_admin_action(
                update.effective_user.id,
                'edit_user_field',
                user_id,
                f"Changed {field_display} to {value}"
            )
            
            # Log user action if balance changed
            if field == 'balance' and old_value is not None:
                await db.log_user_action(
                    user_id,
                    'balance_changed_by_admin',
                    f"Balance changed from ${old_value:.2f} to ${value:.2f} by admin {update.effective_user.id}"
                )
                logger.info(f"User action logged: balance changed from ${old_value:.2f} to ${value:.2f} for user {user_id}")
            
            logger.info(f"Admin {update.effective_user.id} changed {field_display} to {value} for user {user_id}")
            
            # Refresh user info - get by user_id from database
            import aiosqlite
            user = None
            async with aiosqlite.connect(db.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)) as cursor:
                    row = await cursor.fetchone()
                    if row:
                        user = dict(row)
            
            logger.info(f"Retrieved user after update: user_id={user_id}, balance={user.get('balance') if user else 'None'}")
            
            # Send confirmation and show updated user info
            if user:
                # Try to get actual Telegram username
                telegram_username = "none"
                try:
                    chat = await context.bot.get_chat(user['telegram_id'])
                    if chat.username:
                        telegram_username = chat.username
                    elif chat.first_name:
                        telegram_username = chat.first_name
                except Exception:
                    telegram_username = user.get('username', 'none')
                
                # Check if banned or frozen
                is_banned = await db.is_user_banned(user_id=user['user_id'])
                is_frozen = await db.is_user_frozen(user['user_id'])
                
                status_text = ""
                if is_banned:
                    status_text += "🚫 <b>Banned</b>\n"
                if is_frozen:
                    status_text += "❄️ <b>Frozen</b>\n"
                
                # Get daily limit
                today = datetime.now().strftime('%Y-%m-%d')
                daily_limit = await db.get_daily_limit(user['user_id'], today)
                submitted_today = daily_limit.get('sessions_submitted', 0)
                
                # Get withdrawal history count
                withdrawals = await db.get_user_withdrawals(user['user_id'])
                withdrawal_count = len(withdrawals)
                
                # Get submission history count
                async with aiosqlite.connect(db.db_path) as conn:
                    conn.row_factory = aiosqlite.Row
                    async with conn.execute('''
                        SELECT COUNT(*) as count FROM session_submissions WHERE user_id = ?
                    ''', (user['user_id'],)) as cursor:
                        row = await cursor.fetchone()
                        submission_count = row['count'] if row else 0
                
                # Display referral threshold info
                referral_threshold = user.get('referral_min_sessions')
                referral_threshold_text = f"🔢 <b>Referral Threshold:</b> {referral_threshold if referral_threshold else '300 (default)'}\n"
                
                # Calculate display balance
                display_balance = get_display_balance(user['balance'], user.get('balance_on_withdrawal', 0))
                
                user_info = f"""
👤 <b>User Information</b>

🆔 <b>User ID:</b> {user['telegram_id']}
👤 <b>Username:</b> {telegram_username}
📱 <b>Telegram ID:</b> {user['telegram_id']}
💰 <b>Balance:</b> ${display_balance:.2f}
💸 <b>On Withdrawal:</b> ${user['balance_on_withdrawal']:.2f}
📊 <b>Total Sessions:</b> {user['total_sessions_submitted']}
📊 <b>Submitted today:</b> {submitted_today} из 25
✅ <b>Valid:</b> {user['valid_sessions']}
❌ <b>Invalid:</b> {user['invalid_sessions']}
💵 <b>Earned:</b> ${user['total_earned']:.2f}
📋 <b>Status:</b> {user['status']}
🎁 <b>Рефералка:</b> {'Включена' if user['referral_enabled'] else 'Выключена'}
{referral_threshold_text}📜 <b>Upload History:</b> {submission_count}
💸 <b>Withdrawal History:</b> {withdrawal_count}
📅 <b>Created:</b> {user['created_at']}

{status_text}

✅ <b>{field_display}</b> changed to <b>{value}</b>
"""
                
                keyboard = [
                    [InlineKeyboardButton("✏️ Edit Data", callback_data=f"admin_edit_user_{user['user_id']}")],
                    [InlineKeyboardButton("🚫 Ban", callback_data=f"admin_ban_{user['user_id']}")],
                    [InlineKeyboardButton("❄️ Freeze", callback_data=f"admin_freeze_{user['user_id']}")],
                    [InlineKeyboardButton("🗑️ Delete Account", callback_data=f"admin_delete_{user['user_id']}")],
                    [InlineKeyboardButton("🔙 Back", callback_data="admin_users")]
                ]
                
                if is_banned:
                    keyboard.insert(2, [InlineKeyboardButton("✅ Unban", callback_data=f"admin_unban_{user['user_id']}")])
                if is_frozen:
                    keyboard.insert(3, [InlineKeyboardButton("✅ Unfreeze", callback_data=f"admin_unfreeze_{user['user_id']}")])
                
                await update.message.reply_text(
                    user_info,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode=ParseMode.HTML
                )
                
                # Send notification to user if balance was changed
                if field == 'balance' and user:
                    try:
                        notification_text = f"💰 <b>Your balance has been changed!</b>\n\n"
                        notification_text += f"New balance: <b>${value:.2f}</b>\n\n"
                        notification_text += f"Changed by administrator."
                        
                        await context.bot.send_message(
                            user['telegram_id'],
                            notification_text,
                            parse_mode=ParseMode.HTML
                        )
                        logger.info(f"Notification sent to user {user['telegram_id']} about balance change")
                    except Exception as e:
                        logger.error(f"Failed to send notification to user {user.get('telegram_id')}: {e}")
            
            # Clear editing state and end conversation
            context.user_data.pop('admin_editing_user_id', None)
            context.user_data.pop('admin_editing_field', None)
            return ConversationHandler.END
        else:
            await update.message.reply_text("❌ Error updating field!")
            context.user_data.pop('admin_editing_user_id', None)
            context.user_data.pop('admin_editing_field', None)
            return ConversationHandler.END
    except ValueError:
        await update.message.reply_text("❌ Invalid format! Enter correct value.")
        return ADMIN_EDIT_FIELD
    except Exception as e:
        logger.error(f"Error editing field: {e}", exc_info=True)
        await update.message.reply_text(f"❌ Error: {str(e)}")
        context.user_data.pop('admin_editing_user_id', None)
        context.user_data.pop('admin_editing_field', None)
        return ConversationHandler.END
    
    context.user_data.pop('admin_editing_user_id', None)
    context.user_data.pop('admin_editing_field', None)
    return ConversationHandler.END


async def admin_ban_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ban user menu"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    user_id = int(query.data.split('_')[-1])
    context.user_data['admin_banning_user_id'] = user_id
    
    keyboard = [
        [InlineKeyboardButton("🚫 Permanent Ban", callback_data=f"admin_ban_type_permanent")],
        [InlineKeyboardButton("⏰ Temporary Ban", callback_data=f"admin_ban_type_temporary")],
        [InlineKeyboardButton("👻 Shadow Ban", callback_data=f"admin_ban_type_shadow")],
        [InlineKeyboardButton("🔙 Back", callback_data=f"admin_find_user_back_{user_id}")]
    ]
    
    await query.edit_message_text(
        "🚫 <b>Ban User</b>\n\nSelect ban type:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )


async def admin_set_ban_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set ban type and ask for reason"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    ban_type = query.data.split('_')[-1]
    context.user_data['admin_ban_type'] = ban_type
    
    user_id = context.user_data.get('admin_banning_user_id')
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Back", callback_data=f"admin_ban_{user_id}")]
    ])
    
    await query.edit_message_text(
        "🚫 <b>Ban User</b>\n\nEnter ban reason:",
        reply_markup=keyboard,
        parse_mode=ParseMode.HTML
    )
    
    return ADMIN_SET_BAN_REASON


async def handle_ban_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle ban reason and execute ban"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    user_id = context.user_data.get('admin_banning_user_id')
    ban_type = context.user_data.get('admin_ban_type')
    reason = update.message.text.strip()
    
    if not user_id or not ban_type:
        await update.message.reply_text("❌ Error! Try again.")
        return ConversationHandler.END
    
    # Get user
    user = await db.get_user_by_telegram_id(user_id) if user_id else None
    if not user:
        async with aiosqlite.connect(db.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    user = dict(row)
    
    if not user:
        await update.message.reply_text("❌ User not found!")
        return ConversationHandler.END
    
    # Calculate expires_at for temporary ban (7 days)
    expires_at = None
    if ban_type == 'temporary':
        expires_at = datetime.now() + timedelta(days=7)
    
    success = await db.ban_user(
        user['user_id'],
        user['telegram_id'],
        ban_type,
        reason,
        update.effective_user.id,
        expires_at
    )
    
    if success:
        # Log admin action
        await db.log_admin_action(
            update.effective_user.id,
            'ban_user',
            user['user_id'],
            f"Banned with type {ban_type}, reason: {reason}"
        )
        
        await update.message.reply_text(
            f"✅ User <b>{user['username']}</b> banned!\n"
            f"Тип: {ban_type}\n"
            f"Причина: {reason}",
            parse_mode=ParseMode.HTML
        )
    else:
        await update.message.reply_text("❌ Error banning user!")
    
    context.user_data.pop('admin_banning_user_id', None)
    context.user_data.pop('admin_ban_type', None)
    return ConversationHandler.END


async def admin_unban_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Unban user"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    user_id = int(query.data.split('_')[-1])
    success = await db.unban_user(user_id)
    
    if success:
        await db.log_admin_action(
            update.effective_user.id,
            'unban_user',
            user_id,
            "User unbanned"
        )
        await query.answer("✅ User unbanned!", show_alert=True)
    else:
        await query.answer("❌ Error!", show_alert=True)
    
    # Refresh user info
    user = await db.get_user_by_telegram_id(user_id) if user_id else None
    if user:
        await show_user_actions(update, context, user)


async def admin_freeze_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Freeze user menu"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    user_id = int(query.data.split('_')[-1])
    context.user_data['admin_freezing_user_id'] = user_id
    
    keyboard = [
        [InlineKeyboardButton("❄️ Permanent Freeze", callback_data=f"admin_freeze_type_permanent")],
        [InlineKeyboardButton("⏰ Temporary Freeze", callback_data=f"admin_freeze_type_temporary")],
        [InlineKeyboardButton("🔙 Back", callback_data=f"admin_find_user_back_{user_id}")]
    ]
    
    await query.edit_message_text(
        "❄️ <b>Freeze User</b>\n\nSelect freeze type:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )


async def admin_set_freeze_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set freeze type and ask for reason"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    freeze_type = query.data.split('_')[-1]
    context.user_data['admin_freeze_type'] = freeze_type
    
    user_id = context.user_data.get('admin_freezing_user_id')
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Back", callback_data=f"admin_freeze_{user_id}")]
    ])
    
    await query.edit_message_text(
        "❄️ <b>Freeze User</b>\n\nEnter freeze reason:",
        reply_markup=keyboard,
        parse_mode=ParseMode.HTML
    )
    
    return ADMIN_SET_FREEZE_REASON


async def handle_freeze_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle freeze reason and execute freeze"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    user_id = context.user_data.get('admin_freezing_user_id')
    freeze_type = context.user_data.get('admin_freeze_type')
    reason = update.message.text.strip()
    
    if not user_id or not freeze_type:
        await update.message.reply_text("❌ Error! Try again.")
        return ConversationHandler.END
    
    # Get user
    user = await db.get_user_by_telegram_id(user_id) if user_id else None
    if not user:
        async with aiosqlite.connect(db.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    user = dict(row)
    
    if not user:
        await update.message.reply_text("❌ User not found!")
        return ConversationHandler.END
    
    is_permanent = (freeze_type == 'permanent')
    expires_at = None
    if not is_permanent:
        expires_at = datetime.now() + timedelta(days=7)
    
    success = await db.freeze_user(
        user['user_id'],
        reason,
        update.effective_user.id,
        is_permanent,
        expires_at
    )
    
    if success:
        await db.log_admin_action(
            update.effective_user.id,
            'freeze_user',
            user['user_id'],
            f"Frozen with type {freeze_type}, reason: {reason}"
        )
        
        await update.message.reply_text(
            f"✅ User <b>{user['username']}</b> frozen!\n"
            f"Тип: {freeze_type}\n"
            f"Причина: {reason}",
            parse_mode=ParseMode.HTML
        )
    else:
        await update.message.reply_text("❌ Error freezing user!")
    
    context.user_data.pop('admin_freezing_user_id', None)
    context.user_data.pop('admin_freeze_type', None)
    return ConversationHandler.END


async def admin_unfreeze_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Unfreeze user"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    user_id = int(query.data.split('_')[-1])
    success = await db.unfreeze_user(user_id)
    
    if success:
        await db.log_admin_action(
            update.effective_user.id,
            'unfreeze_user',
            user_id,
            "User unfrozen"
        )
        await query.answer("✅ User unfrozen!", show_alert=True)
    else:
        await query.answer("❌ Error!", show_alert=True)
    
    # Refresh user info
    user = await db.get_user_by_telegram_id(user_id) if user_id else None
    if user:
        await show_user_actions(update, context, user)


async def admin_delete_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Delete user (soft delete)"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    user_id = int(query.data.split('_')[-1])
    
    keyboard = [
        [InlineKeyboardButton("✅ Confirm", callback_data=f"admin_delete_confirm_{user_id}")],
        [InlineKeyboardButton("❌ Cancel", callback_data=f"admin_find_user_back_{user_id}")]
    ]
    
    await query.edit_message_text(
        "🗑️ <b>Delete Account</b>\n\n"
        "⚠️ This action will delete all user data!\n"
        "Confirm deletion:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )


async def admin_delete_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Confirm user deletion"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    user_id = int(query.data.split('_')[-1])
    success = await db.delete_user(user_id)
    
    if success:
        await db.log_admin_action(
            update.effective_user.id,
            'delete_user',
            user_id,
            "User deleted"
        )
        await query.edit_message_text(
            "✅ User deleted!",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="admin_users")]])
        )
    else:
        await query.answer("❌ Error deleting user!", show_alert=True)


# Handler to go back to user view after editing
async def admin_find_user_back(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Go back to user view after editing"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    query = update.callback_query
    await query.answer()
    
    user_id = int(query.data.split('_')[-1])
    
    # Get user
    user = await db.get_user_by_telegram_id(user_id) if user_id else None
    if not user:
        import aiosqlite
        async with aiosqlite.connect(db.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    user = dict(row)
    
    if user:
        await show_user_actions(update, context, user)
        return ConversationHandler.END
    else:
        await query.edit_message_text(
            "❌ User not found!",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="admin_users")]])
        )
        return ConversationHandler.END


# ==================== СТАТИСТИКА ====================

async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show bot statistics"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    import aiosqlite
    from datetime import datetime, timedelta
    
    # Получаем статистику
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        
        # Общее количество пользователей
        async with conn.execute('SELECT COUNT(*) as count FROM users') as cursor:
            total_users = (await cursor.fetchone())['count']
        
        # Активные пользователи (за последние 30 дней)
        thirty_days_ago = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        async with conn.execute('''
            SELECT COUNT(DISTINCT user_id) as count 
            FROM session_submissions 
            WHERE submitted_at >= ?
        ''', (thirty_days_ago,)) as cursor:
            active_users = (await cursor.fetchone())['count']
        
        # Общий баланс всех пользователей
        async with conn.execute('SELECT SUM(balance) as total FROM users') as cursor:
            row = await cursor.fetchone()
            total_balance = row['total'] if row['total'] else 0
        
        # Баланс на выводе
        async with conn.execute('SELECT SUM(balance_on_withdrawal) as total FROM users') as cursor:
            row = await cursor.fetchone()
            balance_on_withdrawal = row['total'] if row['total'] else 0
        
        # Общее количество сданных сессий
        async with conn.execute('SELECT SUM(total_sessions_submitted) as total FROM users') as cursor:
            row = await cursor.fetchone()
            total_sessions = row['total'] if row['total'] else 0
        
        # Валидных сессий
        async with conn.execute('SELECT SUM(valid_sessions) as total FROM users') as cursor:
            row = await cursor.fetchone()
            valid_sessions = row['total'] if row['total'] else 0
        
        # Невалидных сессий
        async with conn.execute('SELECT SUM(invalid_sessions) as total FROM users') as cursor:
            row = await cursor.fetchone()
            invalid_sessions = row['total'] if row['total'] else 0
        
        # Общая сумма заработано
        async with conn.execute('SELECT SUM(total_earned) as total FROM users') as cursor:
            row = await cursor.fetchone()
            total_earned = row['total'] if row['total'] else 0
        
        # Количество выводов
        async with conn.execute('SELECT COUNT(*) as count FROM withdrawals') as cursor:
            total_withdrawals = (await cursor.fetchone())['count']
        
        # Сумма всех выводов
        async with conn.execute('SELECT SUM(amount) as total FROM withdrawals WHERE status = "completed"') as cursor:
            row = await cursor.fetchone()
            total_withdrawn = row['total'] if row['total'] else 0
        
        # Количество pending выводов
        async with conn.execute('SELECT COUNT(*) as count FROM withdrawals WHERE status = "pending"') as cursor:
            pending_withdrawals = (await cursor.fetchone())['count']
        
        # Количество забаненных
        async with conn.execute('''
            SELECT COUNT(DISTINCT user_id) as count 
            FROM bans 
            WHERE is_active = 1 
            AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
        ''') as cursor:
            banned_users = (await cursor.fetchone())['count']
        
        # Количество замороженных
        async with conn.execute('''
            SELECT COUNT(DISTINCT user_id) as count 
            FROM freezes 
            WHERE is_active = 1 
            AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
        ''') as cursor:
            frozen_users = (await cursor.fetchone())['count']
        
        # Verified sellers
        async with conn.execute('SELECT COUNT(*) as count FROM users WHERE status = "verified"') as cursor:
            verified_sellers = (await cursor.fetchone())['count']
        
        # Сессии за сегодня
        today = datetime.now().strftime('%Y-%m-%d')
        async with conn.execute('''
            SELECT COUNT(*) as count 
            FROM session_submissions 
            WHERE DATE(submitted_at) = ?
        ''', (today,)) as cursor:
            sessions_today = (await cursor.fetchone())['count']
    
    # Формируем текст статистики
    stats_text = f"""📊 <b>Bot Statistics</b>

👥 <b>Users:</b>
• Total users: {total_users}
• Active (30 days): {active_users}
• Verified sellers: {verified_sellers}
• Banned: {banned_users}
• Frozen: {frozen_users}

💰 <b>Finance:</b>
• Total balance: ${total_balance:.2f}
• On withdrawal: ${balance_on_withdrawal:.2f}
• Total earned: ${total_earned:.2f}
• Withdrawn: ${total_withdrawn:.2f}

📤 <b>Sessions:</b>
• Total submitted: {total_sessions}
• Valid: {valid_sessions}
• Invalid: {invalid_sessions}
• Submitted today: {sessions_today}

💸 <b>Withdrawals:</b>
• Total withdrawals: {total_withdrawals}
• Pending: {pending_withdrawals}
• Withdrawn: ${total_withdrawn:.2f}
"""
    
    keyboard = [
        [InlineKeyboardButton("🔄 Refresh", callback_data="admin_stats")],
        [InlineKeyboardButton("🔙 Back", callback_data="admin_main_menu")]
    ]
    
    await query.edit_message_text(
        stats_text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )


# ==================== НАСТРОЙКИ ====================

async def admin_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show settings menu - choose target"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    if query:
        await query.answer()
    else:
        query = None
    
    settings_text = """⚙️ <b>Bot Settings</b>

Select who to change settings for:
"""
    
    keyboard = [
        [InlineKeyboardButton("🌐 For All", callback_data="admin_settings_all")],
        [InlineKeyboardButton("👤 For User", callback_data="admin_settings_user")],
        [InlineKeyboardButton("🔙 Back", callback_data="admin_main_menu")]
    ]
    
    if query:
        await query.edit_message_text(
            settings_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=ParseMode.HTML
        )
    else:
        await update.message.reply_text(
            settings_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=ParseMode.HTML
        )


async def admin_settings_select_target(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle settings target selection (all or user)"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    if query.data == "admin_settings_all":
        context.user_data['settings_target'] = 'all'
        await admin_settings_list(update, context)
    elif query.data == "admin_settings_user":
        context.user_data['settings_target'] = 'user'
        await query.edit_message_text(
            "👤 <b>Settings for User</b>\n\n"
            "Отправьте: Telegram ID",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Back", callback_data="admin_settings")]
            ]),
            parse_mode=ParseMode.HTML
        )
        return ADMIN_SETTINGS_ENTER_USERNAME


async def admin_settings_enter_username(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle Telegram ID input for user-specific settings"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    search_term = update.message.text.strip()
    
    # Only search by Telegram ID
    if not search_term.isdigit():
        await update.message.reply_text(
            "❌ <b>Invalid format!</b>\n\n"
            "Отправьте: Telegram ID (число)",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Back", callback_data="admin_settings")]
            ]),
            parse_mode=ParseMode.HTML
        )
        return ADMIN_SETTINGS_ENTER_USERNAME
    
    telegram_id = int(search_term)
    user = await db.get_user_by_telegram_id(telegram_id)
    
    if not user:
        await update.message.reply_text(
            "❌ <b>User not found!</b>\n\n"
            "Отправьте: Telegram ID",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Back", callback_data="admin_settings")]
            ]),
            parse_mode=ParseMode.HTML
        )
        return ADMIN_SETTINGS_ENTER_USERNAME
    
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
    
    context.user_data['settings_target_username'] = telegram_username
    context.user_data['settings_target_user_id'] = user['user_id']
    
    await admin_settings_list(update, context)
    return ConversationHandler.END


async def admin_settings_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show list of settings to edit"""
    if not await check_admin(update, context):
        return
    
    target = context.user_data.get('settings_target', 'all')
    target_text = "🌐 <b>for all</b>" if target == 'all' else f"👤 <b>for user</b>"
    
    if target == 'user':
        username = context.user_data.get('settings_target_username', '')
        target_text = f"👤 <b>for user: {username}</b>"
    
    # Получаем текущие настройки из БД или используем значения по умолчанию
    session_price_buy_min = await db.get_setting("session_price_buy_min", str(SESSION_PRICE_BUY_MIN))
    session_price_buy_max = await db.get_setting("session_price_buy_max", str(SESSION_PRICE_BUY_MAX))
    check_time_min = await db.get_setting("check_time_min", str(CHECK_TIME_PER_ACCOUNT_MIN))
    check_time_max = await db.get_setting("check_time_max", str(CHECK_TIME_PER_ACCOUNT_MAX))
    check_time_bulk_min = await db.get_setting("check_time_bulk_min", str(CHECK_TIME_PER_ACCOUNT_BULK_MIN))
    check_time_bulk_max = await db.get_setting("check_time_bulk_max", str(CHECK_TIME_PER_ACCOUNT_BULK_MAX))
    daily_limit = await db.get_setting("daily_session_limit", str(DAILY_SESSION_LIMIT))
    min_withdrawal = await db.get_setting("min_withdrawal_amount", str(MIN_WITHDRAWAL_AMOUNT))
    withdrawal_time = await db.get_setting("withdrawal_time_hours", str(WITHDRAWAL_TIME_HOURS))
    
    settings_text = f"""⚙️ <b>Bot Settings</b>

{target_text}

💰 <b>Session Prices:</b>
• Buy from: ${float(session_price_buy_min):.2f}
• Buy to: ${float(session_price_buy_max):.2f}

⏱ <b>Check Time (minutes):</b>
• Minimum: {float(check_time_min):.1f}
• Maximum: {float(check_time_max):.1f}
• Bulk minimum: {float(check_time_bulk_min):.1f}
• Bulk maximum: {float(check_time_bulk_max):.1f}

<i>Check Time - estimated time to verify one session file. For 1-4 sessions use min/max, for 5+ sessions use bulk min/max.</i>

📊 <b>Limits:</b>
• Daily session limit: {int(daily_limit)}
• Min withdrawal amount: ${float(min_withdrawal):.2f}
• Withdrawal processing time: {int(withdrawal_time)} hours

Select setting to edit:
"""
    
    keyboard = [
        [InlineKeyboardButton("💰 Buy Price (from)", callback_data="admin_setting_session_price_buy_min")],
        [InlineKeyboardButton("💰 Buy Price (to)", callback_data="admin_setting_session_price_buy_max")],
        [InlineKeyboardButton("⏱ Check Time (min)", callback_data="admin_setting_check_time_min")],
        [InlineKeyboardButton("⏱ Check Time (max)", callback_data="admin_setting_check_time_max")],
        [InlineKeyboardButton("⏱ Bulk Time (min)", callback_data="admin_setting_check_time_bulk_min")],
        [InlineKeyboardButton("⏱ Bulk Time (max)", callback_data="admin_setting_check_time_bulk_max")],
        [InlineKeyboardButton("📊 Daily Limit", callback_data="admin_setting_daily_limit")],
        [InlineKeyboardButton("💸 Min Withdrawal", callback_data="admin_setting_min_withdrawal")],
        [InlineKeyboardButton("⏱ Withdrawal Processing Time", callback_data="admin_setting_withdrawal_time")],
        [InlineKeyboardButton("🔙 Back", callback_data="admin_settings")]
    ]
    
    query = update.callback_query
    if query:
        try:
            await query.answer()
            await query.edit_message_text(
                settings_text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            logger.error(f"Error editing message in admin_settings_list: {e}")
            # If message has a file, try to edit caption instead
            try:
                await query.edit_message_caption(
                    caption=settings_text,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode=ParseMode.HTML
                )
            except Exception as e2:
                logger.error(f"Error editing caption in admin_settings_list: {e2}")
                # Fallback: send new message
                await query.message.reply_text(
                    settings_text,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode=ParseMode.HTML
                )
    else:
        await update.message.reply_text(
            settings_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=ParseMode.HTML
        )
    
    # Clear editing state when returning to list
    context.user_data.pop('admin_editing_setting', None)
    
    return ConversationHandler.END


async def admin_setting_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle setting selection"""
    if not await check_admin(update, context):
        return
    
    query = update.callback_query
    await query.answer()
    
    setting_key = query.data.replace("admin_setting_", "")
    
    # Маппинг ключей на названия
    setting_names = {
        "session_price_buy_min": "Buy price from ($)",
        "session_price_buy_max": "Buy price to ($)",
        "check_time_min": "Check time minimum (minutes)",
        "check_time_max": "Check time maximum (minutes)",
        "check_time_bulk_min": "Bulk time minimum (minutes)",
        "check_time_bulk_max": "Bulk time maximum (minutes)",
        "daily_limit": "Daily session limit",
        "min_withdrawal": "Min withdrawal amount ($)",
        "withdrawal_time": "Withdrawal processing time (hours)"
    }
    
    setting_name = setting_names.get(setting_key, setting_key)
    
    # Получаем текущее значение
    current_value = await db.get_setting(setting_key, "")
    
    context.user_data['admin_editing_setting'] = setting_key
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Back", callback_data="admin_settings_list")]
    ])
    
    message_text = (
        f"✏️ <b>Edit Setting</b>\n\n"
        f"<b>Setting:</b> {setting_name}\n"
        f"<b>Current value:</b> {current_value if current_value else 'not set'}\n\n"
        f"Enter new value:"
    )
    
    try:
        await query.edit_message_text(
            message_text,
            reply_markup=keyboard,
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Error editing message in admin_setting_select: {e}")
        # If message has a file, try to edit caption instead
        try:
            await query.edit_message_caption(
                caption=message_text,
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
        except Exception as e2:
            logger.error(f"Error editing caption in admin_setting_select: {e2}")
            # Fallback: send new message
            await query.message.reply_text(
                message_text,
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
    
    return ADMIN_SETTINGS_EDIT


async def admin_setting_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save setting value"""
    if not await check_admin(update, context):
        return ConversationHandler.END
    
    setting_key = context.user_data.get('admin_editing_setting')
    if not setting_key:
        await update.message.reply_text("❌ Error! Setting not selected.")
        return ConversationHandler.END
    
    try:
        new_value = update.message.text.strip()
        
        # Валидация в зависимости от типа настройки
        if setting_key in ["session_price_buy_min", "session_price_buy_max", "min_withdrawal"]:
            value = float(new_value)
            if value < 0:
                await update.message.reply_text("❌ Value cannot be negative!")
                return ADMIN_SETTINGS_EDIT
        elif setting_key in ["check_time_min", "check_time_max", "check_time_bulk_min", "check_time_bulk_max"]:
            value = float(new_value)
            if value < 0:
                await update.message.reply_text("❌ Time cannot be negative!")
                return ADMIN_SETTINGS_EDIT
        elif setting_key == "daily_limit":
            value = int(new_value)
            if value < 1 or value > 1000:
                await update.message.reply_text("❌ Limit must be from 1 to 1000!")
                return ADMIN_SETTINGS_EDIT
        elif setting_key == "withdrawal_time":
            value = int(new_value)
            if value < 1 or value > 168:
                await update.message.reply_text("❌ Time must be from 1 to 168 hours!")
                return ADMIN_SETTINGS_EDIT
        else:
            value = new_value
        
        # Сохраняем в БД
        await db.set_setting(setting_key, str(value))
        
        # Логируем действие
        await db.log_admin_action(
            update.effective_user.id,
            'change_setting',
            None,
            f"Changed {setting_key} to {value}"
        )
        
        await update.message.reply_text(
            f"✅ Setting <b>{setting_key}</b> changed to <b>{value}</b>!",
            parse_mode=ParseMode.HTML
        )
        
        context.user_data.pop('admin_editing_setting', None)
        
        # Возвращаемся в меню настроек - отправляем новое сообщение
        # так как update содержит message, а не callback_query
        target = context.user_data.get('settings_target', 'all')
        target_text = "🌐 <b>for all</b>" if target == 'all' else f"👤 <b>for user</b>"
        
        if target == 'user':
            username = context.user_data.get('settings_target_username', '')
            target_text = f"👤 <b>for user: {username}</b>"
        
        # Получаем текущие настройки из БД
        session_price_buy_min = await db.get_setting("session_price_buy_min", str(SESSION_PRICE_BUY_MIN))
        session_price_buy_max = await db.get_setting("session_price_buy_max", str(SESSION_PRICE_BUY_MAX))
        check_time_min = await db.get_setting("check_time_min", str(CHECK_TIME_PER_ACCOUNT_MIN))
        check_time_max = await db.get_setting("check_time_max", str(CHECK_TIME_PER_ACCOUNT_MAX))
        check_time_bulk_min = await db.get_setting("check_time_bulk_min", str(CHECK_TIME_PER_ACCOUNT_BULK_MIN))
        check_time_bulk_max = await db.get_setting("check_time_bulk_max", str(CHECK_TIME_PER_ACCOUNT_BULK_MAX))
        daily_limit = await db.get_setting("daily_session_limit", str(DAILY_SESSION_LIMIT))
        min_withdrawal = await db.get_setting("min_withdrawal_amount", str(MIN_WITHDRAWAL_AMOUNT))
        withdrawal_time = await db.get_setting("withdrawal_time_hours", str(WITHDRAWAL_TIME_HOURS))
        
        settings_text = f"""⚙️ <b>Bot Settings</b>

{target_text}

💰 <b>Session Prices:</b>
• Buy from: ${float(session_price_buy_min):.2f}
• Buy to: ${float(session_price_buy_max):.2f}

⏱ <b>Check Time (minutes):</b>
• Minimum: {float(check_time_min):.1f}
• Maximum: {float(check_time_max):.1f}
• Bulk minimum: {float(check_time_bulk_min):.1f}
• Bulk maximum: {float(check_time_bulk_max):.1f}

<i>Check Time - estimated time to verify one session file. For 1-4 sessions use min/max, for 5+ sessions use bulk min/max.</i>

📊 <b>Limits:</b>
• Daily session limit: {int(daily_limit)}
• Min withdrawal amount: ${float(min_withdrawal):.2f}
• Withdrawal processing time: {int(withdrawal_time)} hours

Select setting to edit:
"""
        
        keyboard = [
            [InlineKeyboardButton("💰 Buy Price (from)", callback_data="admin_setting_session_price_buy_min")],
            [InlineKeyboardButton("💰 Buy Price (to)", callback_data="admin_setting_session_price_buy_max")],
            [InlineKeyboardButton("⏱ Check Time (min)", callback_data="admin_setting_check_time_min")],
            [InlineKeyboardButton("⏱ Check Time (max)", callback_data="admin_setting_check_time_max")],
            [InlineKeyboardButton("⏱ Bulk Time (min)", callback_data="admin_setting_check_time_bulk_min")],
            [InlineKeyboardButton("⏱ Bulk Time (max)", callback_data="admin_setting_check_time_bulk_max")],
            [InlineKeyboardButton("📊 Daily Limit", callback_data="admin_setting_daily_limit")],
            [InlineKeyboardButton("💸 Min Withdrawal", callback_data="admin_setting_min_withdrawal")],
            [InlineKeyboardButton("⏱ Withdrawal Processing Time", callback_data="admin_setting_withdrawal_time")],
            [InlineKeyboardButton("🔙 Back", callback_data="admin_settings")]
        ]
        
        await update.message.reply_text(
            settings_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=ParseMode.HTML
        )
        
        return ConversationHandler.END
        
    except ValueError:
        await update.message.reply_text("❌ Invalid format! Enter number.")
        return ADMIN_SETTINGS_EDIT
    except Exception as e:
        logger.error(f"Error saving setting: {e}")
        await update.message.reply_text("❌ Error saving setting!")
        return ConversationHandler.END


# Continue with submission handling, withdrawals, broadcast, etc. in next part...

