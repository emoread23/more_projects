"""Delete data handler (fake delete with stats clear)"""

import asyncio
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from database import db
from keyboards import main_menu_keyboard
from handlers.menu import check_user_auth
from utils import log_to_admin
from config import GENERAL_LOGS_CHAT_ID
import logging

logger = logging.getLogger(__name__)


async def edit_message_safe(query, text: str, reply_markup=None, parse_mode=None):
    """Safely edit message - works with both text and photo messages"""
    try:
        # Check if message has photo
        if query.message.photo:
            # Edit caption for photo message
            await query.message.edit_caption(
                caption=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
        else:
            # Edit text for text message
            await query.edit_message_text(
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
    except Exception as e:
        logger.error(f"Error editing message: {e}")
        # Fallback: try to send new message
        try:
            if query.message.photo:
                # Send new photo with caption
                with open('profile.jpeg', 'rb') as photo:
                    await query.message.reply_photo(
                        photo=photo,
                        caption=text,
                        reply_markup=reply_markup,
                        parse_mode=parse_mode
                    )
            else:
                await query.message.reply_text(
                    text=text,
                    reply_markup=reply_markup,
                    parse_mode=parse_mode
                )
            # Delete old message
            try:
                await query.message.delete()
            except:
                pass
        except Exception as e2:
            logger.error(f"Error in fallback: {e2}")


async def confirm_delete_first(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """First confirmation for data deletion"""
    query = update.callback_query
    await query.answer()
    
    user = await check_user_auth(update, context)
    if not user:
        return
    
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    
    keyboard = [
        [InlineKeyboardButton("Yes, I'm sure", callback_data="delete_confirm_2")],
        [InlineKeyboardButton("Cancel", callback_data="menu_profile")]
    ]
    
    await edit_message_safe(
        query,
        "⚠️ **Are you sure you want to delete all your data?**\n\n"
        "This will clear:\n"
        "• Your balance\n"
        "• All statistics\n"
        "• Session history\n"
        "• Withdrawal history\n\n"
        "Are you sure?",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )


async def confirm_delete_second(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Second confirmation for data deletion"""
    query = update.callback_query
    await query.answer()
    
    user = await check_user_auth(update, context)
    if not user:
        return
    
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    
    keyboard = [
        [InlineKeyboardButton("🔴 YES, DELETE EVERYTHING", callback_data="delete_confirm_final")],
        [InlineKeyboardButton("Cancel", callback_data="menu_profile")]
    ]
    
    await edit_message_safe(
        query,
        "🔴 **ARE YOU ABSOLUTELY SURE??**\n\n"
        "⚠️ **THIS ACTION CANNOT BE UNDONE!**\n\n"
        "All your data will be permanently deleted:\n"
        "• Balance: ${:.2f}\n"
        "• Valid sessions: {}\n"
        "• Total earned: ${:.2f}\n\n"
        "**LAST CHANCE TO CANCEL!**".format(
            user['balance'],
            user['valid_sessions'],
            user['total_earned']
        ),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )


async def delete_data_final(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Final deletion - clear stats and chat history"""
    query = update.callback_query
    await query.answer()
    
    user = await check_user_auth(update, context)
    if not user:
        return
    
    # Clear user statistics (NOT delete from DB, just reset stats)
    success = await db.clear_user_stats(user['user_id'])
    
    if success:
        # Send final message
        try:
            if query.message.photo:
                await query.message.edit_caption(
                    caption="✅ **You have been removed from database**\n\n"
                    "All your data has been deleted.\n\n"
                    "Thank you for using our service.",
                    parse_mode="Markdown"
                )
                msg = query.message
            else:
                msg = await query.edit_message_text(
                    "✅ **You have been removed from database**\n\n"
                    "All your data has been deleted.\n\n"
                    "Thank you for using our service.",
                    parse_mode="Markdown"
                )
        except Exception as e:
            logger.error(f"Error editing final message: {e}")
            msg = await query.message.reply_text(
                "✅ **You have been removed from database**\n\n"
                "All your data has been deleted.\n\n"
                "Thank you for using our service.",
                parse_mode="Markdown"
            )
        
        # Log to general logs chat (without buttons)
        if GENERAL_LOGS_CHAT_ID and GENERAL_LOGS_CHAT_ID.strip():
            try:
                log_message = (
                    f"🗑️ <b>User Data Deletion</b>\n\n"
                    f"👤 <b>User:</b> {user['username']}\n"
                    f"🆔 <b>User ID:</b> {user['user_id']}\n"
                    f"📱 <b>Telegram ID:</b> {user['telegram_id']}\n"
                    f"💰 <b>Balance cleared:</b> ${user['balance']:.2f}\n"
                    f"✅ <b>Valid sessions cleared:</b> {user['valid_sessions']}\n"
                    f"💵 <b>Total earned cleared:</b> ${user['total_earned']:.2f}\n\n"
                    f"All user statistics have been reset."
                )
                await context.bot.send_message(
                    chat_id=int(GENERAL_LOGS_CHAT_ID) if GENERAL_LOGS_CHAT_ID.strip().lstrip('-').isdigit() else GENERAL_LOGS_CHAT_ID,
                    text=log_message,
                    parse_mode=ParseMode.HTML
                )
            except Exception as e:
                logger.error(f"Error sending deletion log to general logs: {e}")
        
        logger.info(f"User {user['username']} (ID: {user['user_id']}) requested data deletion (fake)")
        
        # Wait 3 seconds
        await asyncio.sleep(3)
        
        # Try to delete all bot messages in chat
        try:
            from telegram.error import TelegramError, BadRequest
            chat_id = update.effective_chat.id
            deleted_count = 0
            start_id = msg.message_id
            
            # Strategy: Try to delete messages in a wide range, but stop on consecutive failures
            consecutive_failures = 0
            max_consecutive_failures = 200  # Stop after 200 consecutive failures (to handle gaps between bot messages)
            max_messages_to_delete = 100  # Maximum messages to delete
            messages_deleted_backwards = 0
            messages_deleted_forwards = 0
            
            # Delete messages backwards (older messages)
            logger.info(f"Starting to delete messages backwards from {start_id} (max {max_messages_to_delete} messages)")
            for i in range(1, 5000):  # Try up to 5000 messages back
                if messages_deleted_backwards >= max_messages_to_delete:
                    logger.info(f"Reached maximum limit of {max_messages_to_delete} messages to delete")
                    break
                message_id = start_id - i
                if message_id <= 0:
                    break
                
                try:
                    await context.bot.delete_message(chat_id, message_id)
                    deleted_count += 1
                    messages_deleted_backwards += 1
                    consecutive_failures = 0
                    if deleted_count % 10 == 0:
                        logger.info(f"Deleted {deleted_count} messages so far...")
                    if messages_deleted_backwards >= max_messages_to_delete:
                        logger.info(f"Reached maximum limit of {max_messages_to_delete} messages to delete backwards")
                        break
                except BadRequest as e:
                    # BadRequest usually means message doesn't exist or can't be deleted
                    error_msg = str(e).lower()
                    # Don't count as failure if it's just "message not found" - that's normal
                    if "message to delete not found" in error_msg or "message can't be deleted" in error_msg:
                        consecutive_failures += 1
                        if consecutive_failures >= max_consecutive_failures:
                            logger.info(f"Stopped deleting backwards after {consecutive_failures} consecutive failures")
                            break
                    else:
                        # Other BadRequest errors - might be important, but don't stop immediately
                        consecutive_failures += 1
                        if consecutive_failures >= max_consecutive_failures:
                            break
                except TelegramError as e:
                    # Other Telegram errors - might be rate limit or other issues
                    consecutive_failures += 1
                    if "message to delete not found" in str(e).lower() or "message can't be deleted" in str(e).lower():
                        if consecutive_failures >= max_consecutive_failures:
                            break
                    # For rate limits, wait a bit
                    if "too many requests" in str(e).lower() or "flood" in str(e).lower():
                        await asyncio.sleep(1)
                        consecutive_failures = 0  # Reset counter after rate limit
                except Exception as e:
                    consecutive_failures += 1
                    if consecutive_failures >= max_consecutive_failures:
                        break
                
                # Small delay to avoid rate limits
                if i % 10 == 0:
                    await asyncio.sleep(0.1)
                else:
                    await asyncio.sleep(0.02)
            
            # Reset counter and try forward (newer messages)
            consecutive_failures = 0
            remaining_slots = max_messages_to_delete - messages_deleted_backwards
            logger.info(f"Starting to delete messages forwards from {start_id} (remaining slots: {remaining_slots})")
            for i in range(1, 500):
                if messages_deleted_forwards >= remaining_slots:
                    logger.info(f"Reached maximum limit for forwards deletion")
                    break
                    
                message_id = start_id + i
                
                try:
                    await context.bot.delete_message(chat_id, message_id)
                    deleted_count += 1
                    messages_deleted_forwards += 1
                    consecutive_failures = 0
                    if messages_deleted_forwards >= remaining_slots:
                        logger.info(f"Reached maximum limit for forwards deletion")
                        break
                except BadRequest as e:
                    error_msg = str(e).lower()
                    if "message to delete not found" in error_msg or "message can't be deleted" in error_msg:
                        consecutive_failures += 1
                        if consecutive_failures >= max_consecutive_failures:
                            logger.info(f"Stopped deleting forwards after {consecutive_failures} consecutive failures")
                            break
                    else:
                        consecutive_failures += 1
                        if consecutive_failures >= max_consecutive_failures:
                            break
                except TelegramError as e:
                    consecutive_failures += 1
                    if "message to delete not found" in str(e).lower() or "message can't be deleted" in str(e).lower():
                        if consecutive_failures >= max_consecutive_failures:
                            break
                    if "too many requests" in str(e).lower() or "flood" in str(e).lower():
                        await asyncio.sleep(1)
                        consecutive_failures = 0
                except Exception as e:
                    consecutive_failures += 1
                    if consecutive_failures >= max_consecutive_failures:
                        break
                
                await asyncio.sleep(0.02)
            
            logger.info(f"Total deleted {deleted_count} messages from chat {chat_id}")
                
        except Exception as e:
            logger.error(f"Error clearing chat history: {e}")
        
        # Send fresh start message
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="👋 Chat cleared. Send /start to begin again."
        )
    else:
        await edit_message_safe(
            query,
            "❌ Error occurred. Please try again later.",
            reply_markup=main_menu_keyboard()
        )

