"""Withdrawal history handlers"""

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
import logging

from database import db
from keyboards import back_to_profile_keyboard
from texts import (
    WITHDRAWAL_HISTORY, WITHDRAWAL_HISTORY_ITEM, NO_WITHDRAWAL_HISTORY
)
from handlers.menu import check_user_auth
from datetime import datetime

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


async def show_withdrawal_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show withdrawal history"""
    query = update.callback_query
    await query.answer()
    
    user = await check_user_auth(update, context)
    if not user:
        return
    
    # Get withdrawal history
    withdrawals = await db.get_user_withdrawals(user['user_id'])
    
    if not withdrawals:
        await edit_message_safe(
            query,
            NO_WITHDRAWAL_HISTORY,
            reply_markup=back_to_profile_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return
    
    # Format history
    history_items = []
    for w in withdrawals[:10]:  # Show last 10
        memo = ""
        if w['memo'] and w['memo'] != '':
            memo = f"📝 Memo: <code>{w['memo']}</code>\n"
        
        # Format date
        try:
            date_obj = datetime.strptime(w['requested_at'], '%Y-%m-%d %H:%M:%S')
            date_str = date_obj.strftime('%Y-%m-%d %H:%M')
        except:
            date_str = w['requested_at']
        
        # Format status
        status_emoji = {
            'pending': '⏳',
            'processing': '🔄',
            'completed': '✅',
            'cancelled': '❌'
        }
        status = f"{status_emoji.get(w['status'], '❓')} {w['status'].title()}"
        
        history_items.append(
            WITHDRAWAL_HISTORY_ITEM.format(
                amount=w['amount'],
                network=w['network'],
                address=w['address'],
                memo=memo,
                date=date_str,
                status=status
            )
        )
    
    history_text = "\n".join(history_items)
    
    await edit_message_safe(
        query,
        WITHDRAWAL_HISTORY.format(
            history=history_text,
            count=len(withdrawals)
        ),
        reply_markup=back_to_profile_keyboard(),
        parse_mode=ParseMode.HTML
    )

