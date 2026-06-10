"""Session submission handlers"""

import os
import random
from datetime import datetime
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode

from database import db
from keyboards import session_submission_keyboard, back_to_menu_keyboard, main_menu_keyboard
from texts import (
    SESSION_UPLOAD_PROMPT, SESSION_FILE_RECEIVED, SESSION_INVALID_FORMAT,
    SESSION_SUBMITTED, SESSION_CHECK_COMPLETE
)
from config import (
    ALLOWED_EXTENSIONS, UPLOAD_FOLDER, MAX_FILE_SIZE_MB,
    CHECK_TIME_PER_ACCOUNT_MIN, CHECK_TIME_PER_ACCOUNT_MAX,
    DAILY_SESSION_LIMIT, SUBMISSIONS_CHAT_ID, GENERAL_LOGS_CHAT_ID
)
from handlers.menu import check_user_auth
from handlers.admin_submissions import send_submission_notification
from utils import log_to_admin
from handlers.moderation import forward_to_moderation_chat
from utils import extract_session_count
from handlers.profile import get_display_balance
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Conversation states
UPLOAD_FILE = 0
FILE_UPLOADED = 1


async def start_session_upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start session upload process"""
    try:
        query = update.callback_query
        if not query:
            logger.warning("start_session_upload called without callback_query")
            return ConversationHandler.END
        
        await query.answer()
        logger.info(f"Starting session upload for user {update.effective_user.id}")
        
        # Force clear any previous conversation state
        # This ensures we can start fresh even if previous conversation didn't end properly
        context.user_data.pop('pending_file', None)
        context.user_data.pop('file_received_message_id', None)
        context.user_data.pop('file_received_chat_id', None)
        
        # Clear conversation state if exists (for python-telegram-bot)
        # The key format is: (chat_id, user_id) -> state
        # We'll let ConversationHandler manage this, but clear our custom data
        
        user = await check_user_auth(update, context)
        if not user:
            logger.warning(f"User {update.effective_user.id} not authenticated")
            return ConversationHandler.END
        
        try:
            # Send photo with caption
            with open('sessions.jpeg', 'rb') as photo:
                await query.message.reply_photo(
                    photo=photo,
                    caption=SESSION_UPLOAD_PROMPT,
                    reply_markup=back_to_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            # Delete old message
            try:
                await query.message.delete()
            except:
                pass
        except Exception as e:
            logger.error(f"Error sending photo in start_session_upload: {e}")
            # If photo send fails, try to send text message
            try:
                with open('sessions.jpeg', 'rb') as photo:
                    await query.message.reply_photo(
                        photo=photo,
                        caption=SESSION_UPLOAD_PROMPT,
                        reply_markup=back_to_menu_keyboard(),
                        parse_mode=ParseMode.HTML
                    )
            except Exception as e2:
                logger.error(f"Error sending photo fallback: {e2}")
                await query.message.reply_text(
                    SESSION_UPLOAD_PROMPT,
                    reply_markup=back_to_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
        
        logger.info(f"Session upload started for user {user['username']}")
        return UPLOAD_FILE
    
    except Exception as e:
        logger.error(f"Error in start_session_upload: {e}", exc_info=True)
        try:
            if update.callback_query:
                await update.callback_query.answer("Error occurred!", show_alert=True)
        except:
            pass
        return ConversationHandler.END


async def handle_file_upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle uploaded session file"""
    try:
        user = await check_user_auth(update, context)
        if not user:
            return ConversationHandler.END
        
        # Get file
        if not update.message or not update.message.document:
            await update.message.reply_text(
                SESSION_INVALID_FORMAT,
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
            return ConversationHandler.END
        
        file = update.message.document
        file_name = file.file_name or "unknown_file"
        
        # Check file extension
        file_ext = os.path.splitext(file_name)[1].lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            await update.message.reply_text(
                SESSION_INVALID_FORMAT,
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
            return ConversationHandler.END
        
        # Check file size
        if not file.file_size:
            await update.message.reply_text(
                "❌ <b>Invalid file!</b>\n\nCannot determine file size.\n\nReturning to main menu...",
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
            return ConversationHandler.END
        
        file_size_mb = file.file_size / (1024 * 1024)
        if file_size_mb > MAX_FILE_SIZE_MB:
            await update.message.reply_text(
                f"❌ <b>File too large!</b>\n\nMaximum size: {MAX_FILE_SIZE_MB} MB\n\nReturning to main menu...",
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
            return ConversationHandler.END
        
        # Calculate file size in KB for display
        file_size_kb = file.file_size / 1024
        
        # Download file
        user_folder = os.path.join(UPLOAD_FOLDER, str(user['user_id']))
        os.makedirs(user_folder, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_filename = f"{timestamp}_{file_name}"
        file_path = os.path.join(user_folder, safe_filename)
        
        try:
            telegram_file = await context.bot.get_file(file.file_id)
            await telegram_file.download_to_drive(file_path)
        except Exception as e:
            logger.error(f"Error downloading file: {e}")
            await update.message.reply_text(
                "❌ <b>Error downloading file!</b>\n\nPlease try again later.",
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
            return ConversationHandler.END
        
        # Store file info in context
        context.user_data['pending_file'] = {
            'filename': file_name,
            'filepath': file_path,
            'size': f"{file_size_kb:.2f} KB"
        }
        
        # Send confirmation message and save its message_id
        sent_message = await update.message.reply_text(
            SESSION_FILE_RECEIVED.format(
                filename=file_name,
                size=f"{file_size_kb:.2f} KB"
            ),
            reply_markup=session_submission_keyboard(),
            parse_mode=ParseMode.HTML
        )
        
        # Save message_id and chat_id for later editing
        context.user_data['file_received_message_id'] = sent_message.message_id
        context.user_data['file_received_chat_id'] = sent_message.chat_id
        
        logger.info(f"File uploaded successfully: {file_name} ({file_size_kb:.2f} KB) for user {user['username']}")
        return FILE_UPLOADED
    
    except Exception as e:
        logger.error(f"Error in handle_file_upload: {e}")
        try:
            await update.message.reply_text(
                "❌ <b>An error occurred!</b>\n\nPlease try again later.",
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
        except:
            pass
        return ConversationHandler.END


async def submit_session_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Submit file for checking"""
    try:
        query = update.callback_query
        if not query:
            logger.warning("submit_session_file called without callback_query")
            return ConversationHandler.END
        
        logger.info(f"Submitting session file for user {update.effective_user.id}")
        await query.answer("Processing...")
        
        user = await check_user_auth(update, context)
        if not user:
            logger.warning(f"User {update.effective_user.id} not authenticated")
            return ConversationHandler.END
        
        pending_file = context.user_data.get('pending_file')
        if not pending_file:
            try:
                await query.edit_message_text(
                    "❌ <b>No file pending.</b>\n\nPlease upload a file first.",
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            except Exception as e:
                logger.error(f"Error editing message: {e}")
                await query.message.reply_text(
                    "❌ <b>No file pending.</b>\n\nPlease upload a file first.",
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            return ConversationHandler.END
        
        # Verify file still exists
        if not os.path.exists(pending_file['filepath']):
            try:
                await query.edit_message_text(
                    "❌ <b>File not found!</b>\n\nPlease upload the file again.",
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            except Exception as e:
                logger.error(f"Error editing message: {e}")
                await query.message.reply_text(
                    "❌ <b>File not found!</b>\n\nPlease upload the file again.",
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            context.user_data.pop('pending_file', None)
            return ConversationHandler.END
        
        # Check if user has pending submissions
        has_pending = await db.has_pending_submissions(user['user_id'])
        if has_pending:
            try:
                await query.edit_message_text(
                    "⏳ <b>Your sessions are under review</b>\n\n"
                    "You cannot submit new sessions while your previous submission is being reviewed.\n\n"
                    "Please wait for the review to complete.",
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            except Exception as e:
                logger.error(f"Error editing message: {e}")
                await query.message.reply_text(
                    "⏳ <b>Your sessions are under review</b>\n\n"
                    "You cannot submit new sessions while your previous submission is being reviewed.\n\n"
                    "Please wait for the review to complete.",
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            context.user_data.pop('pending_file', None)
            return ConversationHandler.END
        
        # Extract session count from file BEFORE creating submission
        session_count = extract_session_count(pending_file['filepath'])
        
        # Check daily limit BEFORE creating submission
        today = datetime.now().strftime('%Y-%m-%d')
        daily_limit = await db.get_daily_limit(user['user_id'], today)
        submitted_today = daily_limit.get('sessions_submitted', 0)
        
        # Check if adding this file would exceed daily limit (25 is allowed, 26+ is not)
        if submitted_today + session_count > DAILY_SESSION_LIMIT:
            try:
                await query.edit_message_text(
                    f"❌ <b>Daily limit exceeded!</b>\n\n"
                    f"You are trying to submit <b>{session_count}</b> sessions.\n"
                    f"You have already submitted <b>{submitted_today}</b> sessions today.\n"
                    f"Total would be <b>{submitted_today + session_count}</b> sessions, "
                    f"which exceeds the daily limit of <b>{DAILY_SESSION_LIMIT}</b> sessions.\n\n"
                    f"Please wait until tomorrow or submit fewer sessions.",
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            except Exception as e:
                logger.error(f"Error editing message: {e}")
                await query.message.reply_text(
                    f"❌ <b>Daily limit exceeded!</b>\n\n"
                    f"You are trying to submit <b>{session_count}</b> sessions.\n"
                    f"You have already submitted <b>{submitted_today}</b> sessions today.\n"
                    f"Total would be <b>{submitted_today + session_count}</b> sessions, "
                    f"which exceeds the daily limit of <b>{DAILY_SESSION_LIMIT}</b> sessions.\n\n"
                    f"Please wait until tomorrow or submit fewer sessions.",
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            context.user_data.pop('pending_file', None)
            return ConversationHandler.END
        
        # Create submission in database
        try:
            submission_id = await db.create_submission(
                user['user_id'],
                pending_file['filename'],
                pending_file['filepath']
            )
            
            # Increment daily limit by session count
            # We need to update the increment function to accept count
            # For now, increment by session_count manually
            import aiosqlite
            async with aiosqlite.connect(db.db_path) as conn:
                await conn.execute('''
                    INSERT INTO daily_limits (user_id, date, sessions_submitted)
                    VALUES (?, ?, ?)
                    ON CONFLICT(user_id, date) 
                    DO UPDATE SET sessions_submitted = sessions_submitted + ?
                ''', (user['user_id'], today, session_count, session_count))
                await conn.commit()
            
            # Log user action
            await db.log_user_action(
                user['user_id'],
                'submit_sessions',
                f"Submitted file: {pending_file['filename']}, Submission ID: {submission_id}, Sessions: {session_count}"
            )
            
            # Log to general logs chat (without buttons)
            if GENERAL_LOGS_CHAT_ID and GENERAL_LOGS_CHAT_ID.strip():
                try:
                    log_message = (
                        f"📤 <b>New Session Submission</b>\n\n"
                        f"👤 <b>User:</b> {user['username']}\n"
                        f"🆔 <b>User ID:</b> {user['user_id']}\n"
                        f"📱 <b>Telegram ID:</b> {user['telegram_id']}\n"
                        f"📦 <b>Sessions:</b> {session_count}\n"
                        f"📄 <b>File:</b> {pending_file['filename']}\n"
                        f"🆔 <b>Submission ID:</b> {submission_id}\n\n"
                        f"💰 <b>Balance:</b> ${get_display_balance(user['balance'], user.get('balance_on_withdrawal', 0)):.2f}\n"
                        f"✅ <b>Valid sessions:</b> {user['valid_sessions']}\n"
                        f"💵 <b>Total earned:</b> ${user['total_earned']:.2f}"
                    )
                    await context.bot.send_message(
                        chat_id=int(GENERAL_LOGS_CHAT_ID) if GENERAL_LOGS_CHAT_ID.strip().lstrip('-').isdigit() else GENERAL_LOGS_CHAT_ID,
                        text=log_message,
                        parse_mode=ParseMode.HTML
                    )
                except Exception as e:
                    logger.error(f"Error sending session submission log to general logs: {e}")
            
            # Forward to moderation chat
            logger.info(f"Attempting to forward submission {submission_id} to moderation chat (file: {pending_file['filepath']})")
            try:
                await forward_to_moderation_chat(
                    context, submission_id, user, 
                    pending_file['filepath'], session_count
                )
                logger.info(f"Successfully called forward_to_moderation_chat for submission {submission_id}")
            except Exception as e:
                logger.error(f"Error forwarding to moderation chat: {e}", exc_info=True)
            
            # Send notification to admin chat (keep for compatibility)
            try:
                await send_submission_notification(context, submission_id, user, pending_file['filepath'])
            except Exception as e:
                logger.error(f"Error sending submission notification: {e}")
                
        except Exception as e:
            logger.error(f"Error creating submission: {e}")
            try:
                await query.edit_message_text(
                    "❌ <b>Database error!</b>\n\nPlease try again later.",
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            except:
                await query.message.reply_text(
                    "❌ <b>Database error!</b>\n\nPlease try again later.",
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            return ConversationHandler.END
        
        # Get updated daily limit
        daily_limit = await db.get_daily_limit(user['user_id'], today)
        submitted_today = daily_limit.get('sessions_submitted', 0)
        
        # Update message with daily limit info
        limit_text = f"\n\n📊 Submitted today: {submitted_today} of {DAILY_SESSION_LIMIT}"
        
        try:
            await query.edit_message_text(
                f"✅ <b>Sessions sent for moderation</b>\n\n"
                f"📦 <b>Sessions:</b> {session_count}\n"
                f"⏳ Please wait while moderation reviews your sessions."
                f"{limit_text}",
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            # If edit fails, send new message
            await query.message.reply_text(
                SESSION_SUBMITTED.format(
                    min_price=12.7,
                    max_price=13.2,
                    time_per_account=int((CHECK_TIME_PER_ACCOUNT_MIN + CHECK_TIME_PER_ACCOUNT_MAX) / 2),
                    total_time=estimated_time,
                    session_count=session_count
                ),
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
        
        # Clear pending file
        context.user_data.pop('pending_file', None)
        context.user_data.pop('file_received_message_id', None)
        
        # TODO: In production, send to checking queue
        logger.info(f"Session submission {submission_id} created for user {user['username']}")
        
        return ConversationHandler.END
    
    except Exception as e:
        logger.error(f"Error in submit_session_file: {e}")
        try:
            if update.callback_query:
                await update.callback_query.answer("Error occurred!", show_alert=True)
                try:
                    await update.callback_query.edit_message_text(
                        "❌ <b>An error occurred!</b>\n\nPlease try again later.",
                        reply_markup=main_menu_keyboard(),
                        parse_mode=ParseMode.HTML
                    )
                except:
                    await update.callback_query.message.reply_text(
                        "❌ <b>An error occurred!</b>\n\nPlease try again later.",
                        reply_markup=main_menu_keyboard(),
                        parse_mode=ParseMode.HTML
                    )
        except:
            pass
        return ConversationHandler.END


async def change_session_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Change uploaded file"""
    try:
        query = update.callback_query
        if not query:
            return ConversationHandler.END
        
        await query.answer()
        
        # Delete old file if exists
        pending_file = context.user_data.get('pending_file')
        if pending_file and os.path.exists(pending_file['filepath']):
            try:
                os.remove(pending_file['filepath'])
            except Exception as e:
                logger.error(f"Error deleting file: {e}")
        
        context.user_data.pop('pending_file', None)
        context.user_data.pop('file_received_message_id', None)
        
        try:
            await query.edit_message_text(
                SESSION_UPLOAD_PROMPT,
                reply_markup=back_to_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            await query.message.reply_text(
                SESSION_UPLOAD_PROMPT,
                reply_markup=back_to_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
        
        return UPLOAD_FILE
    
    except Exception as e:
        logger.error(f"Error in change_session_file: {e}")
        return ConversationHandler.END


async def cancel_session_upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel session upload"""
    # Clear all session-related data
    context.user_data.pop('pending_file', None)
    context.user_data.pop('file_received_message_id', None)
    context.user_data.pop('file_received_chat_id', None)
    
    try:
        if update.callback_query:
            await update.callback_query.answer()
            await update.callback_query.edit_message_text(
                "❌ <b>Upload cancelled.</b>",
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
        else:
            await update.message.reply_text(
                "❌ <b>Upload cancelled.</b>",
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
    except Exception as e:
        logger.error(f"Error in cancel_session_upload: {e}")
        try:
            if update.message:
                await update.message.reply_text(
                    "❌ <b>Upload cancelled.</b>",
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
        except:
            pass
    
    return ConversationHandler.END

