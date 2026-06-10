"""Main menu handlers"""

import logging
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from database import db
from keyboards import main_menu_keyboard, back_to_menu_keyboard, contacts_keyboard
from texts import MAIN_MENU_TEXT, CONTACTS_TEXT, FAQ_RULES_TEXT, PRIVACY_POLICY_TEXT
from config import SUPPORT_USERNAME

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
                with open('mst.jpeg', 'rb') as photo:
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


async def get_main_menu_text(user: dict) -> str:
    """Generate main menu text"""
    # Build menu text
    menu_text = """🏠 <b>Main Menu</b>

⭐️ <b>The most recognized exchange in this community</b>
🚀 <b>Be with us!</b>

<b>Prohibited:</b>
• Using additional accounts
• Reselling
• Attempts to deceive administration
• Insulting administration
• Spam/flood in private messages to administration
• Deliberate upload of low-quality sessions (more than 60% of limit)

<b>Additionally:</b>
• If you encounter errors, contact support or owner
• Exchange restrictions/commissions may apply
• We pay $5 for finding serious bugs

<b>Welcome! Choose an option below:</b>"""
    
    return menu_text


async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show main menu with user statistics"""
    from telegram.ext import ConversationHandler
    from datetime import datetime
    
    query = update.callback_query
    
    # Get user data
    user_id = update.effective_user.id
    user = await db.get_user_by_telegram_id(user_id)
    
    if not user:
        if query:
            await query.answer()
            await query.edit_message_text(
                "❌ Please /start the bot first!",
                parse_mode=ParseMode.HTML
            )
        else:
            await update.message.reply_text(
                "❌ Please /start the bot first!",
                parse_mode=ParseMode.HTML
            )
        return ConversationHandler.END
    
    # Get menu text with user statistics
    menu_text = await get_main_menu_text(user)
    
    if query:
        await query.answer()
        try:
            # Send photo with caption
            with open('mst.jpeg', 'rb') as photo:
                await query.message.reply_photo(
                    photo=photo,
                    caption=menu_text,
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
            # Delete old message
            try:
                await query.message.delete()
            except:
                pass
        except Exception as e:
            # If photo send fails, try to send text message
            logger.error(f"Error sending photo in show_main_menu: {e}")
            try:
                with open('mst.jpeg', 'rb') as photo:
                    await query.message.reply_photo(
                        photo=photo,
                        caption=menu_text,
                        reply_markup=main_menu_keyboard(),
                        parse_mode=ParseMode.HTML
                    )
            except Exception as e2:
                logger.error(f"Error sending photo fallback: {e2}")
                await query.message.reply_text(
                    menu_text,
                    reply_markup=main_menu_keyboard(),
                    parse_mode=ParseMode.HTML
                )
    else:
        # Send photo with caption
        with open('mst.jpeg', 'rb') as photo:
            await update.message.reply_photo(
                photo=photo,
                caption=menu_text,
                reply_markup=main_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
    
    # Clear conversation data when returning to menu
    context.user_data.pop('pending_file', None)
    context.user_data.pop('file_received_message_id', None)
    context.user_data.pop('file_received_chat_id', None)
    
    # Return END to properly exit conversation if called from ConversationHandler
    return ConversationHandler.END


async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle main menu selections"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    user = await db.get_user_by_telegram_id(user_id)
    
    if not user:
        await edit_message_safe(
            query,
            "❌ Please /start the bot first!",
            parse_mode=ParseMode.HTML
        )
        return
    
    # Store user in context for quick access
    context.user_data['user'] = user
    
    data = query.data
    
    if data == "menu_contacts":
        # Send photo with caption
        with open('contacts.jpeg', 'rb') as photo:
            await query.message.reply_photo(
                photo=photo,
                caption=CONTACTS_TEXT,
                reply_markup=contacts_keyboard(SUPPORT_USERNAME),
                parse_mode=ParseMode.HTML
            )
        # Delete old message
        try:
            await query.message.delete()
        except:
            pass
    elif data == "menu_faq":
        # FAQ text is too long for caption, send as new text message
        try:
            await query.message.reply_text(
                FAQ_RULES_TEXT.format(
                    support_username=SUPPORT_USERNAME
                ),
                reply_markup=back_to_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
            # Try to delete old message if it's a photo
            if query.message.photo:
                try:
                    await query.message.delete()
                except:
                    pass
        except Exception as e:
            logger.error(f"Error sending FAQ: {e}")
    elif data == "menu_privacy":
        # Privacy Policy text is too long for caption, send as new text message
        try:
            await query.message.reply_text(
                PRIVACY_POLICY_TEXT.format(
                    support_username=SUPPORT_USERNAME
                ),
                reply_markup=back_to_menu_keyboard(),
                parse_mode=ParseMode.HTML
            )
            # Try to delete old message if it's a photo
            if query.message.photo:
                try:
                    await query.message.delete()
                except:
                    pass
        except Exception as e:
            logger.error(f"Error sending Privacy Policy: {e}")
    # Other menu items (menu_profile, menu_submit_sessions) are handled in separate handlers


async def check_user_auth(update: Update, context: ContextTypes.DEFAULT_TYPE) -> dict:
    """Check if user is authenticated and return user data"""
    user_id = update.effective_user.id
    user = await db.get_user_by_telegram_id(user_id)
    
    if not user:
        if update.callback_query:
            await update.callback_query.answer()
            await update.callback_query.edit_message_text(
                "❌ Please /start the bot first!"
            )
        else:
            await update.message.reply_text(
                "❌ Please /start the bot first!"
            )
        return None
    
    return user

