"""Profile and account management handlers"""

from telegram import Update, InputMediaPhoto
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode
import logging

logger = logging.getLogger(__name__)

from database import db
from keyboards import profile_keyboard, auth_keyboard, cancel_keyboard, main_menu_keyboard, back_to_profile_keyboard
from texts import (
    PROFILE_TEXT, UNVERIFIED_STATUS_PROGRESS, VERIFIED_STATUS,
    PASSWORD_CHANGE_OLD, PASSWORD_CHANGE_NEW, PASSWORD_CHANGE_CONFIRM,
    PASSWORD_CHANGE_SUCCESS, PASSWORD_CHANGE_FAILED,
    REFERRAL_LOCKED, REFERRAL_UNLOCKED, REFERRAL_INFO
)
from config import MIN_VALID_SESSIONS_FOR_VERIFIED, MIN_VALID_SESSIONS_FOR_REFERRAL, REFERRAL_CODE_ACCESS_IDS, DAILY_SESSION_LIMIT
from handlers.menu import check_user_auth
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Conversation states
PASSWORD_OLD, PASSWORD_NEW, PASSWORD_CONFIRM = range(3)
CUSTOM_CODE_TIME = 10


def get_display_balance(balance: float, balance_on_withdrawal: float = 0) -> float:
    """Calculate display balance: if balance is negative but has funds on withdrawal, show 0"""
    if balance < 0 and balance_on_withdrawal > 0:
        return 0
    return balance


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


async def show_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show user profile"""
    query = update.callback_query
    if query:
        await query.answer()
    
    user = await check_user_auth(update, context)
    if not user:
        return
    
    # Format balance display
    balance_text = f"${user['balance']:.2f}"
    if user['balance_on_withdrawal'] > 0:
        balance_text += f" (On withdrawal: ${user['balance_on_withdrawal']:.2f})"
    
    # Format status
    status = user['status'].title()
    if user['status'] == 'verified':
        status_progress = VERIFIED_STATUS
    else:
        status_progress = UNVERIFIED_STATUS_PROGRESS.format(
            valid=user['valid_sessions'],
            required=MIN_VALID_SESSIONS_FOR_VERIFIED
        )
    
    # Check if referral is enabled (use personal threshold or global default)
    required_sessions = user.get('referral_min_sessions') or MIN_VALID_SESSIONS_FOR_REFERRAL
    referral_enabled = user['valid_sessions'] >= required_sessions
    
    # Get Telegram username and ID
    telegram_username = update.effective_user.username or "none"
    telegram_id = update.effective_user.id
    
    # Get daily limit info
    today = datetime.now().strftime('%Y-%m-%d')
    daily_limit_data = await db.get_daily_limit(user['user_id'], today)
    submitted_today = daily_limit_data.get('sessions_submitted', 0)
    daily_limit_count = daily_limit_data.get('daily_limit', DAILY_SESSION_LIMIT)
    
    # Calculate display balance: if balance is negative but has funds on withdrawal, show 0
    display_balance = get_display_balance(user['balance'], user['balance_on_withdrawal'])
    
    profile_message = PROFILE_TEXT.format(
        balance=display_balance,
        on_withdrawal=f" (On withdrawal: ${user['balance_on_withdrawal']:.2f})" if user['balance_on_withdrawal'] > 0 else "",
        total_sessions=user['total_sessions_submitted'],
        valid_sessions=user['valid_sessions'],
        invalid_sessions=user['invalid_sessions'],
        total_earned=user['total_earned'],
        submitted_today=submitted_today,
        daily_limit=daily_limit_count,
        telegram_username=telegram_username,
        telegram_id=telegram_id,
        status=status,
        status_progress=status_progress
    )
    
    if query:
        try:
            # Try to edit message with photo
            with open('profile.jpeg', 'rb') as photo:
                await query.message.edit_media(
                    media=InputMediaPhoto(media=photo, caption=profile_message, parse_mode=ParseMode.HTML),
                    reply_markup=profile_keyboard(referral_enabled)
                )
        except Exception as e:
            # If edit fails (e.g., message is text), send new photo
            logger.error(f"Error editing message with photo: {e}")
            try:
                with open('profile.jpeg', 'rb') as photo:
                    await query.message.reply_photo(
                        photo=photo,
                        caption=profile_message,
                        reply_markup=profile_keyboard(referral_enabled),
                        parse_mode=ParseMode.HTML
                    )
                # Delete old message
                try:
                    await query.message.delete()
                except:
                    pass
            except Exception as e2:
                logger.error(f"Error sending photo: {e2}")
                # Fallback to text
                await edit_message_safe(
                    query,
                    profile_message,
                    reply_markup=profile_keyboard(referral_enabled),
                    parse_mode=ParseMode.HTML
                )
    else:
        # Send photo with caption
        with open('profile.jpeg', 'rb') as photo:
            await update.message.reply_photo(
                photo=photo,
                caption=profile_message,
                reply_markup=profile_keyboard(referral_enabled),
                parse_mode=ParseMode.HTML
            )


async def referral_system(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show referral system info"""
    query = update.callback_query
    
    user = await check_user_auth(update, context)
    if not user:
        await query.answer("Authentication failed", show_alert=True)
        return
    
    telegram_id = update.effective_user.id
    
    # Check if user has access to code generation
    if telegram_id in REFERRAL_CODE_ACCESS_IDS:
        # Show code generation menu
        await query.answer()  # Remove loading indicator
        from keyboards import referral_code_time_keyboard
        await edit_message_safe(
            query,
            "🔑 <b>Access Code Generator</b>\n\n"
            "Select code validity time (in minutes):",
            reply_markup=referral_code_time_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return
    
    # Regular user - check personal referral threshold or use global default
    required_sessions = user.get('referral_min_sessions') or MIN_VALID_SESSIONS_FOR_REFERRAL
    
    logger.info(f"Referral button pressed by user {user['username']}, valid_sessions: {user['valid_sessions']}, required: {required_sessions}")
    
    if user['valid_sessions'] < required_sessions:
        await query.answer(
            REFERRAL_LOCKED.format(
                valid=user['valid_sessions'],
                required=required_sessions
            ),
            show_alert=True
        )
        logger.info(f"Showed LOCKED message to user {user['username']} (need {required_sessions})")
        return
    
    # User reached required sessions - show message to contact owner
    await query.answer(
        REFERRAL_UNLOCKED,
        show_alert=True
    )
    logger.info(f"Showed UNLOCKED message to user {user['username']}")
    return


async def generate_access_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Generate temporary access code"""
    query = update.callback_query
    await query.answer()
    
    user = await check_user_auth(update, context)
    if not user:
        await query.answer("Authentication failed", show_alert=True)
        return
    
    telegram_id = update.effective_user.id
    
    # Check if user has access
    if telegram_id not in REFERRAL_CODE_ACCESS_IDS:
        await query.answer("❌ Access denied!", show_alert=True)
        return
    
    callback_data = query.data
    
    # Handle custom time - this should be handled by ConversationHandler entry point
    # This check is just a fallback
    if callback_data == "ref_code_time_custom":
        await edit_message_safe(
            query,
            "✏️ <b>Custom Time</b>\n\n"
            "Enter the validity time in minutes (1-999999):\n\n"
            "Example: 120 (for 2 hours)",
            reply_markup=cancel_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return CUSTOM_CODE_TIME
    
    # Handle infinite time
    if callback_data == "ref_code_time_infinite":
        validity_minutes = 999999  # Very large number (practically infinite)
    else:
        # Extract time from callback_data: ref_code_time_20 -> 20
        try:
            validity_minutes = int(callback_data.split('_')[-1])
        except (ValueError, IndexError):
            await query.answer("❌ Invalid time!", show_alert=True)
            return
    
    # Generate and create code
    await _create_and_show_code(query, telegram_id, validity_minutes)


async def handle_custom_code_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle custom code time input"""
    try:
        user = await check_user_auth(update, context)
        if not user:
            return ConversationHandler.END
        
        telegram_id = update.effective_user.id
        
        # Check if user has access
        if telegram_id not in REFERRAL_CODE_ACCESS_IDS:
            await update.message.reply_text("❌ Access denied!")
            return ConversationHandler.END
        
        # Get input
        if not update.message or not update.message.text:
            await update.message.reply_text(
                "❌ Please enter a number.",
                reply_markup=cancel_keyboard()
            )
            return CUSTOM_CODE_TIME
        
        try:
            validity_minutes = int(update.message.text.strip())
            
            # Validate range
            if validity_minutes < 1 or validity_minutes > 999999:
                await update.message.reply_text(
                    "❌ <b>Invalid time!</b>\n\n"
                    "Please enter a number between 1 and 999999 minutes.\n\n"
                    "Try again:",
                    reply_markup=cancel_keyboard(),
                    parse_mode=ParseMode.HTML
                )
                return CUSTOM_CODE_TIME
        except ValueError:
            await update.message.reply_text(
                "❌ <b>Invalid input!</b>\n\n"
                "Please enter a valid number (1-999999).\n\n"
                "Try again:",
                reply_markup=cancel_keyboard(),
                parse_mode=ParseMode.HTML
            )
            return CUSTOM_CODE_TIME
        
        # Generate and create code
        from keyboards import back_to_profile_keyboard
        import random
        import string
        
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=12))
        success = await db.create_access_code(code, telegram_id, validity_minutes)
        
        if not success:
            await update.message.reply_text(
                "❌ Error creating code!",
                reply_markup=back_to_profile_keyboard()
            )
            return ConversationHandler.END
        
        await update.message.reply_text(
            f"✅ <b>Access Code Generated</b>\n\n"
            f"🔑 <b>Code:</b> <code>{code}</code>\n"
            f"⏱ <b>Valid for:</b> {validity_minutes} minutes\n\n"
            f"Share this code with users. They can use it when starting the bot.\n\n"
            f"⚠️ <b>Note:</b> Code expires in {validity_minutes} minutes and can only be used once.",
            reply_markup=back_to_profile_keyboard(),
            parse_mode=ParseMode.HTML
        )
        
        logger.info(f"Generated access code {code} for {validity_minutes} minutes by user {telegram_id}")
        return ConversationHandler.END
        
    except Exception as e:
        logger.error(f"Error in handle_custom_code_time: {e}")
        await update.message.reply_text(
            "❌ An error occurred. Please try again.",
            reply_markup=cancel_keyboard()
        )
        return ConversationHandler.END


async def _create_and_show_code(query, telegram_id: int, validity_minutes: int):
    """Helper function to create and show access code"""
    import random
    import string
    from keyboards import back_to_profile_keyboard
    
    # Generate random 12-character code
    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=12))
    
    # Create code in database
    success = await db.create_access_code(code, telegram_id, validity_minutes)
    
    if not success:
        await query.answer("❌ Error creating code!", show_alert=True)
        return
    
    # Show generated code
    if validity_minutes == 999999:
        validity_text = "♾️ Infinite (never expires)"
        note_text = "⚠️ <b>Note:</b> Code never expires and can only be used once."
    else:
        validity_text = f"{validity_minutes} minutes"
        note_text = f"⚠️ <b>Note:</b> Code expires in {validity_minutes} minutes and can only be used once."
    
    await edit_message_safe(
        query,
        f"✅ <b>Access Code Generated</b>\n\n"
        f"🔑 <b>Code:</b> <code>{code}</code>\n"
        f"⏱ <b>Valid for:</b> {validity_text}\n\n"
        f"Share this code with users. They can use it when starting the bot.\n\n"
        f"{note_text}",
        reply_markup=back_to_profile_keyboard(),
        parse_mode=ParseMode.HTML
    )
    
    logger.info(f"Generated access code {code} for {validity_minutes} minutes by user {telegram_id}")


async def start_password_change(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start password change process"""
    query = update.callback_query
    await query.answer()
    
    user = await check_user_auth(update, context)
    if not user:
        return ConversationHandler.END
    
    await edit_message_safe(
        query,
        PASSWORD_CHANGE_OLD,
        reply_markup=cancel_keyboard(),
        parse_mode=ParseMode.HTML
    )
    
    return PASSWORD_OLD


async def password_old_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle old password input"""
    old_password = update.message.text.strip()
    
    user = await check_user_auth(update, context)
    if not user:
        return ConversationHandler.END
    
    # Verify old password
    password_hash = db.hash_password(old_password)
    if password_hash != user['password_hash']:
        await update.message.reply_text(
            PASSWORD_CHANGE_FAILED.format(reason="Incorrect current password"),
            reply_markup=main_menu_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return ConversationHandler.END
    
    context.user_data['old_password'] = old_password
    
    await update.message.reply_text(
        PASSWORD_CHANGE_NEW,
        reply_markup=cancel_keyboard(),
        parse_mode=ParseMode.HTML
    )
    
    return PASSWORD_NEW


async def password_new_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle new password input"""
    new_password = update.message.text.strip()
    
    if len(new_password) < 4:
        await update.message.reply_text(
            "❌ <b>Password too short!</b> Minimum 4 characters.\n\n" + PASSWORD_CHANGE_NEW,
            reply_markup=cancel_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return PASSWORD_NEW
    
    context.user_data['new_password'] = new_password
    
    await update.message.reply_text(
        PASSWORD_CHANGE_CONFIRM,
        reply_markup=cancel_keyboard(),
        parse_mode=ParseMode.HTML
    )
    
    return PASSWORD_CONFIRM


async def password_confirm_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle password confirmation"""
    password_confirm = update.message.text.strip()
    new_password = context.user_data.get('new_password')
    
    if new_password != password_confirm:
        await update.message.reply_text(
            PASSWORD_CHANGE_FAILED.format(reason="Passwords don't match"),
            reply_markup=main_menu_keyboard(),
            parse_mode=ParseMode.HTML
        )
        context.user_data.clear()
        return ConversationHandler.END
    
    user = await check_user_auth(update, context)
    if not user:
        return ConversationHandler.END
    
    # Update password
    success = await db.update_user_password(user['user_id'], new_password)
    
    if success:
        await update.message.reply_text(
            PASSWORD_CHANGE_SUCCESS.format(password=new_password),
            reply_markup=main_menu_keyboard(),
            parse_mode=ParseMode.HTML
        )
        
        # Log to admin
        logger.info(f"Password changed for user {user['username']} (ID: {user['user_id']})")
    else:
        await update.message.reply_text(
            PASSWORD_CHANGE_FAILED.format(reason="Database error"),
            reply_markup=main_menu_keyboard(),
            parse_mode=ParseMode.HTML
        )
    
    context.user_data.clear()
    return ConversationHandler.END


async def switch_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Switch to different account"""
    query = update.callback_query
    await query.answer()
    
    # Clear user data and show auth menu
    context.user_data.clear()
    
    await edit_message_safe(
        query,
        "🔄 Switching account...\n\nPlease login with different credentials:",
        reply_markup=auth_keyboard()
    )


async def cancel_password_change(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel password change"""
    context.user_data.clear()
    
    await update.message.reply_text(
        "❌ <b>Password change cancelled.</b>",
        reply_markup=main_menu_keyboard(),
        parse_mode=ParseMode.HTML
    )
    
    return ConversationHandler.END

