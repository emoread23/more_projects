"""Authentication handlers (simple registration with subscription check)"""

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode, ChatMemberStatus

from database import db
from keyboards import main_menu_keyboard
from texts import WELCOME_TEXT, REFERRAL_PROMPT, REFERRAL_NOT_FOUND, MUST_SUBSCRIBE
from handlers.menu import get_main_menu_text
from config import NEWS_CHANNEL_ID, NEWS_CHANNEL_USERNAME, REFERRAL_LOGS_CHAT_ID, REFERRAL_CODE_ACCESS_IDS
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
import logging

logger = logging.getLogger(__name__)

# Conversation states
WAITING_REFERRAL = 0


async def check_subscription(context, user_id: int) -> bool:
    """Check if user is subscribed to news channel"""
    try:
        member = await context.bot.get_chat_member(NEWS_CHANNEL_ID, user_id)
        return member.status in [ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER]
    except Exception as e:
        logger.error(f"Error checking subscription: {e}")
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user_id = update.effective_user.id
    
    # Check if user is already registered
    user = await db.get_user_by_telegram_id(user_id)
    
    if user:
        # User is registered, show main menu
        menu_text = await get_main_menu_text(user)
        with open('mst.jpeg', 'rb') as photo:
            await update.message.reply_photo(
                photo=photo,
                caption=menu_text,
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
        return ConversationHandler.END
    
    # New user, ask for referral username
    await update.message.reply_text(
        REFERRAL_PROMPT,
        parse_mode=ParseMode.HTML
    )
    
    return WAITING_REFERRAL


async def handle_referral(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle referral username input or access code"""
    input_text = update.message.text.strip()
    
    # Check if input is an access code (12 characters, uppercase letters and digits)
    import re
    if re.match(r'^[A-Z0-9]{12}$', input_text):
        # Check if code has been used
        is_used = await db.check_access_code_used(input_text)
        if is_used:
            await update.message.reply_text(
                "❌ <b>Access code already used!</b>\n\n"
                "This code has already been used and can only be used once.\n\n"
                "Please enter a valid referral username or a new access code.",
                parse_mode=ParseMode.HTML
            )
            return WAITING_REFERRAL
        
        # Try to get valid access code
        access_code = await db.get_access_code(input_text)
        
        if access_code:
            # Valid access code - use it
            telegram_id = update.effective_user.id
            
            # Create user first (before marking code as used)
            telegram_username = update.effective_user.username or f"user_{telegram_id}"
            import hashlib
            dummy_password = hashlib.sha256(str(telegram_id).encode()).hexdigest()[:16]
            
            # Use code creator's username as referral (or special marker)
            creator_id = access_code['creator_telegram_id']
            creator_user = await db.get_user_by_telegram_id(creator_id)
            referral_username = creator_user['username'] if creator_user else f"code_{creator_id}"
            
            # Try to create user
            success = await db.create_user(telegram_username, dummy_password, telegram_id, referral_username)
            
            if not success:
                # User might already exist - check if user exists
                existing_user = await db.get_user_by_telegram_id(telegram_id)
                if existing_user:
                    # User already exists, but code should still be marked as used
                    await db.use_access_code(input_text, telegram_id)
                    menu_text = await get_main_menu_text(existing_user)
                    with open('mst.jpeg', 'rb') as photo:
                        await update.message.reply_photo(
                            photo=photo,
                            caption=menu_text,
                            reply_markup=main_menu_keyboard(),
                            parse_mode=ParseMode.HTML
                        )
                    return ConversationHandler.END
                else:
                    # Failed to create user for some other reason
                    await update.message.reply_text(
                        "❌ <b>Error creating account!</b>\n\n"
                        "Please try again or contact support.",
                        parse_mode=ParseMode.HTML
                    )
                    return WAITING_REFERRAL
            
            # Mark code as used AFTER successful user creation (atomic operation)
            code_marked = await db.use_access_code(input_text, telegram_id)
            
            if not code_marked:
                # Code was already used by someone else (race condition)
                logger.warning(f"Code {input_text} was already used by another user (race condition)")
                await update.message.reply_text(
                    "❌ <b>Access code already used!</b>\n\n"
                    "This code was just used by another user.\n\n"
                    "Please enter a valid referral username or a new access code.",
                    parse_mode=ParseMode.HTML
                )
                return WAITING_REFERRAL
            
            logger.info(f"New user registered via access code: {telegram_username} (TG ID: {telegram_id}, Code: {input_text})")
            
            # Log to referral logs chat (only if creator is in REFERRAL_CODE_ACCESS_IDS)
            if REFERRAL_LOGS_CHAT_ID and REFERRAL_LOGS_CHAT_ID.strip() and creator_id in REFERRAL_CODE_ACCESS_IDS:
                try:
                    # Get code details
                    code_details = await db.get_access_code(input_text)
                    validity_minutes = code_details.get('validity_minutes', 'N/A') if code_details else 'N/A'
                    if validity_minutes == -1:
                        validity_text = "♾️ Infinite"
                    else:
                        validity_text = f"{validity_minutes} minutes"
                    
                    log_message = (
                        f"🆕 <b>New Referral</b>\n\n"
                        f"👤 <b>From:</b> {referral_username}\n"
                        f"📱 <b>New User Telegram ID:</b> {telegram_id}\n"
                        f"👤 <b>New User Username:</b> {telegram_username}\n\n"
                        f"🔑 <b>Code used:</b> <code>{input_text}</code>\n"
                        f"⏱ <b>Validity:</b> {validity_text}"
                    )
                    
                    keyboard = [
                        [InlineKeyboardButton("🗑️ Delete Code", callback_data=f"delete_code_{input_text}")]
                    ]
                    
                    await context.bot.send_message(
                        chat_id=int(REFERRAL_LOGS_CHAT_ID) if REFERRAL_LOGS_CHAT_ID.strip().lstrip('-').isdigit() else REFERRAL_LOGS_CHAT_ID,
                        text=log_message,
                        reply_markup=InlineKeyboardMarkup(keyboard),
                        parse_mode=ParseMode.HTML
                    )
                except Exception as e:
                    logger.error(f"Error sending referral log: {e}")
            
            # Get user data and show main menu
            new_user = await db.get_user_by_telegram_id(telegram_id)
            if new_user:
                menu_text = await get_main_menu_text(new_user)
                with open('mst.jpeg', 'rb') as photo:
                    await update.message.reply_photo(
                        photo=photo,
                        caption=menu_text,
                        reply_markup=main_menu_keyboard(),
                        parse_mode=ParseMode.HTML
                    )
            
            return ConversationHandler.END
        else:
            # Invalid or expired code
            await update.message.reply_text(
                "❌ <b>Invalid or expired access code!</b>\n\n"
                "Please enter a valid referral username or access code.",
                parse_mode=ParseMode.HTML
            )
            return WAITING_REFERRAL
    
    # Not an access code - treat as referral username
    referral_username = input_text
    
    # Check if referral username is approved
    is_approved = await db.is_username_approved(referral_username)
    
    if not is_approved:
        await update.message.reply_text(
            REFERRAL_NOT_FOUND,
            parse_mode=ParseMode.HTML
        )
        return WAITING_REFERRAL
    
    # Create user (without login/password - use telegram_id as unique identifier)
    telegram_id = update.effective_user.id
    telegram_username = update.effective_user.username or f"user_{telegram_id}"
    
    # Use telegram data as "username" and generate dummy password
    import hashlib
    dummy_password = hashlib.sha256(str(telegram_id).encode()).hexdigest()[:16]
    
    success = await db.create_user(telegram_username, dummy_password, telegram_id, referral_username)
    
    if not success:
        # User might already exist, just continue
        pass
    
    # Log to admin
    logger.info(f"New user registered: {telegram_username} (TG ID: {telegram_id}, Referred by: {referral_username})")
    
    # Get user data and show main menu
    new_user = await db.get_user_by_telegram_id(telegram_id)
    if new_user:
        menu_text = await get_main_menu_text(new_user)
        with open('mst.jpeg', 'rb') as photo:
            await update.message.reply_photo(
                photo=photo,
                caption=menu_text,
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
    
    return ConversationHandler.END


async def cancel_auth(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel authentication process"""
    context.user_data.clear()
    await update.message.reply_text(
        "❌ Operation cancelled. Send /start to try again."
    )
    return ConversationHandler.END


async def delete_referral_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Delete referral code from logs"""
    query = update.callback_query
    await query.answer()
    
    # Check if user is admin
    from config import ADMIN_IDS
    if update.effective_user.id not in ADMIN_IDS:
        await query.answer("❌ Access denied!", show_alert=True)
        return
    
    # Extract code from callback data
    code = query.data.replace("delete_code_", "")
    
    # Delete code from database
    try:
        import aiosqlite
        async with aiosqlite.connect(db.db_path) as conn:
            await conn.execute('DELETE FROM access_codes WHERE code = ?', (code,))
            await conn.commit()
        
        # Edit message to show it's deleted
        await query.edit_message_text(
            f"✅ <b>Code Deleted</b>\n\n"
            f"🔑 <b>Code:</b> <code>{code}</code>\n\n"
            f"This code has been deleted from the database.",
            parse_mode=ParseMode.HTML
        )
        logger.info(f"Admin {update.effective_user.id} deleted access code {code}")
    except Exception as e:
        logger.error(f"Error deleting code: {e}")
        await query.answer("❌ Error deleting code!", show_alert=True)

