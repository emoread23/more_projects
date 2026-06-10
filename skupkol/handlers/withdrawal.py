"""Withdrawal system handlers"""

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode

from database import db
from keyboards import (
    withdrawal_amount_keyboard, withdrawal_method_keyboard,
    network_selection_keyboard, new_network_selection_keyboard,
    confirm_withdrawal_keyboard, back_to_network_selection_keyboard,
    change_address_keyboard, profile_keyboard, withdrawal_approval_keyboard
)
from texts import (
    WITHDRAWAL_SELECT_AMOUNT, WITHDRAWAL_CUSTOM_AMOUNT,
    WITHDRAWAL_SELECT_METHOD, WITHDRAWAL_SELECT_NETWORK,
    WITHDRAWAL_ENTER_ADDRESS, WITHDRAWAL_ENTER_MEMO,
    WITHDRAWAL_CONFIRM, WITHDRAWAL_SUCCESS, WITHDRAWAL_ENTER_CRYPTO_DETAILS,
    WITHDRAWAL_REJECTED, WITHDRAWAL_CRYPTO_COMPLETED, WITHDRAWAL_CRYPTOBOT_RECEIPT,
    ERROR_NO_BALANCE, ERROR_INSUFFICIENT_BALANCE, ERROR_MINIMUM_WITHDRAWAL,
    ERROR_INVALID_AMOUNT, ERROR_INVALID_ADDRESS
)
from config import MIN_WITHDRAWAL_AMOUNT, WITHDRAWAL_TIME_HOURS, PAYOUT_LOGS_CHAT_ID, ADMIN_IDS
from handlers.menu import check_user_auth
from handlers.profile import edit_message_safe, get_display_balance
import logging

logger = logging.getLogger(__name__)

# Conversation states
(SELECT_AMOUNT, CUSTOM_AMOUNT_INPUT, SELECT_METHOD, SELECT_NETWORK,
 ENTER_ADDRESS, ENTER_MEMO, ENTER_CRYPTO_DETAILS) = range(7)


async def start_withdrawal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start withdrawal process"""
    query = update.callback_query
    if not query:
        logger.warning("start_withdrawal called without callback_query")
        return ConversationHandler.END
    
    logger.info(f"start_withdrawal called by user {update.effective_user.id}")
    
    user = await check_user_auth(update, context)
    if not user:
        logger.warning(f"User {update.effective_user.id} not authenticated in start_withdrawal")
        await query.answer("❌ Authentication failed", show_alert=True)
        return ConversationHandler.END
    
    # Check if user has any balance
    if user['balance'] <= 0:
        logger.info(f"User {user['username']} has no balance: {user['balance']}")
        await query.answer(
            "❌ Нечего выводить! У вас нет средств на балансе.",
            show_alert=True
        )
        return ConversationHandler.END
    
    # Check if user has sufficient balance
    if user['balance'] < MIN_WITHDRAWAL_AMOUNT:
        logger.info(f"User {user['username']} has insufficient balance: {user['balance']} < {MIN_WITHDRAWAL_AMOUNT}")
        await query.answer(
            f"❌ Insufficient balance! Minimum: ${MIN_WITHDRAWAL_AMOUNT:.2f}",
            show_alert=True
        )
        return ConversationHandler.END
    
    # Answer callback query to remove loading indicator
    await query.answer()
    
    logger.info(f"Starting withdrawal for user {user['username']}, balance: {user['balance']}")
    
    # Calculate display balance for user interface
    display_balance = get_display_balance(user['balance'], user.get('balance_on_withdrawal', 0))
    
    # For withdrawal, always send a new text message (don't try to edit photo messages)
    # This ensures buttons work correctly
    try:
        if query.message.photo:
            # If message has photo, send new text message and delete old one
            await query.message.reply_text(
                WITHDRAWAL_SELECT_AMOUNT.format(balance=display_balance),
                reply_markup=withdrawal_amount_keyboard(),
                parse_mode=ParseMode.HTML
            )
            # Try to delete old message
            try:
                await query.message.delete()
            except:
                pass
        else:
            # Edit text message
            await query.edit_message_text(
                WITHDRAWAL_SELECT_AMOUNT.format(balance=display_balance),
                reply_markup=withdrawal_amount_keyboard(),
                parse_mode=ParseMode.HTML
            )
        logger.info(f"Successfully showed withdrawal amount selection for user {user['username']}")
        return SELECT_AMOUNT
    except Exception as e:
        logger.error(f"Error in start_withdrawal: {e}", exc_info=True)
        # Fallback: try to send new message
        try:
            await query.message.reply_text(
                WITHDRAWAL_SELECT_AMOUNT.format(balance=display_balance),
                reply_markup=withdrawal_amount_keyboard(),
                parse_mode=ParseMode.HTML
            )
            return SELECT_AMOUNT
        except Exception as e2:
            logger.error(f"Error in fallback: {e2}")
            await query.answer("❌ Error starting withdrawal. Please try again.", show_alert=True)
            return ConversationHandler.END
    
    return SELECT_AMOUNT


async def select_withdrawal_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle withdrawal amount selection"""
    query = update.callback_query
    await query.answer()
    
    user = await check_user_auth(update, context)
    if not user:
        return ConversationHandler.END
    
    # Calculate display balance for user interface
    display_balance = get_display_balance(user['balance'], user.get('balance_on_withdrawal', 0))
    
    if query.data == "withdraw_amount_100":
        # Withdraw 100% (use real balance for calculation, not display balance)
        amount = user['balance']
        context.user_data['withdrawal_amount'] = amount
        
        await edit_message_safe(
            query,
            WITHDRAWAL_SELECT_METHOD.format(amount=amount),
            reply_markup=withdrawal_method_keyboard(),
            parse_mode=ParseMode.HTML
        )
        
        return SELECT_METHOD
    
    elif query.data == "withdraw_amount_custom":
        # Custom amount
        await edit_message_safe(
            query,
            WITHDRAWAL_CUSTOM_AMOUNT.format(balance=display_balance),
            reply_markup=profile_keyboard(),
            parse_mode=ParseMode.HTML
        )
        
        return CUSTOM_AMOUNT_INPUT


async def custom_amount_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle custom amount input"""
    text = update.message.text.strip()
    
    user = await check_user_auth(update, context)
    if not user:
        return ConversationHandler.END
    
    # Check if user wants to cancel
    if text == "0":
        await update.message.reply_text(
            "❌ Withdrawal cancelled.",
            reply_markup=profile_keyboard()
        )
        return ConversationHandler.END
    
    # Parse amount
    try:
        amount = float(text)
    except ValueError:
        await update.message.reply_text(
            ERROR_INVALID_AMOUNT,
            reply_markup=profile_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return CUSTOM_AMOUNT_INPUT
    
    # Validate amount
    if amount < MIN_WITHDRAWAL_AMOUNT:
        await update.message.reply_text(
            ERROR_MINIMUM_WITHDRAWAL.format(minimum=MIN_WITHDRAWAL_AMOUNT, amount=amount),
            reply_markup=profile_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return CUSTOM_AMOUNT_INPUT
    
    # Calculate display balance for error message
    display_balance = get_display_balance(user['balance'], user.get('balance_on_withdrawal', 0))
    
    if amount > user['balance']:
        await update.message.reply_text(
            ERROR_INSUFFICIENT_BALANCE.format(balance=display_balance, required=amount),
            reply_markup=profile_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return CUSTOM_AMOUNT_INPUT
    
    context.user_data['withdrawal_amount'] = amount
    
    await update.message.reply_text(
        WITHDRAWAL_SELECT_METHOD.format(amount=amount),
        reply_markup=withdrawal_method_keyboard(),
        parse_mode=ParseMode.HTML
    )
    
    return SELECT_METHOD


async def select_withdrawal_method(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle withdrawal method selection"""
    query = update.callback_query
    await query.answer()
    
    user = await check_user_auth(update, context)
    if not user:
        return ConversationHandler.END
    
    amount = context.user_data.get('withdrawal_amount', 0)
    
    if query.data == "withdraw_method_cryptobot":
        # CryptoBot withdrawal - create request immediately
        context.user_data['withdrawal_method'] = 'cryptobot'
        
        # Create withdrawal request in database
        withdrawal_id = await db.create_withdrawal(
            user['user_id'],
            amount,
            'cryptobot',
            'CRYPTOBOT',
            f"cryptobot_{user['telegram_id']}",
            ''
        )
        
        # Show success message to user
        await edit_message_safe(
            query,
            WITHDRAWAL_SUCCESS,
            reply_markup=None,
            parse_mode=ParseMode.HTML
        )
        
        # Log to payout logs with approval buttons
        if PAYOUT_LOGS_CHAT_ID and PAYOUT_LOGS_CHAT_ID.strip():
            try:
                log_message = (
                    f"💸 <b>Withdrawal Request</b>\n\n"
                    f"💳 <b>Withdrawal Method:</b> @send\n\n"
                    f"👤 <b>User:</b> {user['username']}\n"
                    f"🆔 <b>User ID:</b> {user['user_id']}\n"
                    f"📱 <b>Telegram ID:</b> {user['telegram_id']}\n"
                    f"💰 <b>Amount:</b> ${amount:.2f}\n"
                    f"🆔 <b>Withdrawal ID:</b> {withdrawal_id}"
                )
                await context.bot.send_message(
                    chat_id=int(PAYOUT_LOGS_CHAT_ID) if PAYOUT_LOGS_CHAT_ID.strip().lstrip('-').isdigit() else PAYOUT_LOGS_CHAT_ID,
                    text=log_message,
                    reply_markup=withdrawal_approval_keyboard(withdrawal_id),
                    parse_mode=ParseMode.HTML
                )
            except Exception as e:
                logger.error(f"Error sending CryptoBot withdrawal log: {e}")
        
        context.user_data.clear()
        return ConversationHandler.END
    
    elif query.data == "withdraw_method_crypto":
        # Crypto withdrawal - request details in form
        context.user_data['withdrawal_method'] = 'crypto'
        
        await edit_message_safe(
            query,
            WITHDRAWAL_ENTER_CRYPTO_DETAILS,
            reply_markup=None,
            parse_mode=ParseMode.HTML
        )
        
        return ENTER_CRYPTO_DETAILS


async def select_network(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle network selection"""
    query = update.callback_query
    await query.answer()
    
    user = await check_user_auth(update, context)
    if not user:
        return ConversationHandler.END
    
    amount = context.user_data.get('withdrawal_amount', 0)
    
    if query.data == "withdraw_new_address":
        # Show network selection for new address
        await edit_message_safe(
            query,
            WITHDRAWAL_SELECT_NETWORK.format(amount=amount),
            reply_markup=new_network_selection_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return SELECT_NETWORK
    
    elif query.data.startswith("withdraw_network_"):
        # New address - get network
        network = query.data.replace("withdraw_network_", "")
        context.user_data['withdrawal_network'] = network
        
        await edit_message_safe(
            query,
            WITHDRAWAL_ENTER_ADDRESS.format(network=network, amount=amount),
            reply_markup=back_to_network_selection_keyboard(),
            parse_mode=ParseMode.HTML
        )
        
        return ENTER_ADDRESS
    
    elif query.data.startswith("withdraw_saved_"):
        # Saved address
        address_id = int(query.data.replace("withdraw_saved_", ""))
        
        # Get address info
        import aiosqlite
        async with aiosqlite.connect(db.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute('''
                SELECT * FROM saved_addresses WHERE address_id = ?
            ''', (address_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    address_info = dict(row)
                    context.user_data['withdrawal_network'] = address_info['network']
                    context.user_data['withdrawal_address'] = address_info['address']
                    context.user_data['withdrawal_memo'] = address_info['memo'] or '0'
                    context.user_data['address_id'] = address_id
                    
                    # Show confirmation
                    memo_text = ""
                    if address_info['memo'] and address_info['memo'] != '0':
                        memo_text = f"📝 Memo: <code>{address_info['memo']}</code>\n"
                    else:
                        memo_text = "📝 Memo: -\n"
                    
                    await edit_message_safe(
                        query,
                        WITHDRAWAL_CONFIRM.format(
                            amount=amount,
                            network=address_info['network'],
                            address=address_info['address'],
                            memo_text=memo_text,
                            withdrawal_count=address_info['withdrawal_count']
                        ),
                        reply_markup=confirm_withdrawal_keyboard(),
                        parse_mode=ParseMode.HTML
                    )
                    
                    return ENTER_MEMO  # Skip to confirmation
        
        await query.answer("❌ Address not found!", show_alert=True)
        return SELECT_NETWORK


async def enter_address(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle address input"""
    address = update.message.text.strip()
    
    user = await check_user_auth(update, context)
    if not user:
        return ConversationHandler.END
    
    network = context.user_data.get('withdrawal_network')
    amount = context.user_data.get('withdrawal_amount', 0)
    
    # Basic validation (in production, use proper validation for each network)
    if len(address) < 10:
        await update.message.reply_text(
            ERROR_INVALID_ADDRESS.format(network=network),
            reply_markup=back_to_network_selection_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return ENTER_ADDRESS
    
    context.user_data['withdrawal_address'] = address
    
    await update.message.reply_text(
        WITHDRAWAL_ENTER_MEMO.format(network=network, amount=amount, address=address),
        reply_markup=change_address_keyboard(),
        parse_mode=ParseMode.HTML
    )
    
    return ENTER_MEMO


async def enter_memo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle memo input"""
    memo = update.message.text.strip()
    
    user = await check_user_auth(update, context)
    if not user:
        return ConversationHandler.END
    
    context.user_data['withdrawal_memo'] = memo
    
    amount = context.user_data.get('withdrawal_amount', 0)
    network = context.user_data.get('withdrawal_network')
    address = context.user_data.get('withdrawal_address')
    
    # Check if this address exists
    addresses = await db.get_user_addresses(user['user_id'], network)
    withdrawal_count = 0
    
    for addr in addresses:
        if addr['address'] == address:
            withdrawal_count = addr['withdrawal_count']
            break
    
    memo_text = ""
    if memo and memo != '0':
        memo_text = f"📝 Memo: <code>{memo}</code>\n"
    else:
        memo_text = "📝 Memo: -\n"
    
    await update.message.reply_text(
        WITHDRAWAL_CONFIRM.format(
            amount=amount,
            network=network,
            address=address,
            memo_text=memo_text,
            withdrawal_count=withdrawal_count
        ),
        reply_markup=confirm_withdrawal_keyboard(),
        parse_mode=ParseMode.HTML
    )
    
    return ENTER_MEMO


async def confirm_withdrawal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Confirm and process withdrawal"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "withdraw_change_address":
        # Go back to address input
        network = context.user_data.get('withdrawal_network')
        amount = context.user_data.get('withdrawal_amount', 0)
        
        await edit_message_safe(
            query,
            WITHDRAWAL_ENTER_ADDRESS.format(network=network, amount=amount),
            reply_markup=back_to_network_selection_keyboard(),
            parse_mode=ParseMode.HTML
        )
        
        return ENTER_ADDRESS
    
    elif query.data == "withdraw_confirm":
        user = await check_user_auth(update, context)
        if not user:
            return ConversationHandler.END
        
        amount = context.user_data.get('withdrawal_amount', 0)
        network = context.user_data.get('withdrawal_network')
        address = context.user_data.get('withdrawal_address')
        memo = context.user_data.get('withdrawal_memo', '0')
        
        # Check balance again
        if amount > user['balance']:
            await query.answer("❌ Insufficient balance!", show_alert=True)
            context.user_data.clear()
            return ConversationHandler.END
        
        # Create withdrawal request
        withdrawal_id = await db.create_withdrawal(
            user['user_id'],
            amount,
            'crypto',
            network,
            address,
            memo if memo != '0' else ''
        )
        
        # Save address if not exists
        await db.save_address(user['user_id'], network, address, memo if memo != '0' else '')
        
        memo_text = ""
        if memo and memo != '0':
            memo_text = f"📝 Memo: <code>{memo}</code>\n"
        else:
            memo_text = "📝 Memo: -\n"
        
        await edit_message_safe(
            query,
            WITHDRAWAL_SUCCESS,
            reply_markup=None,
            parse_mode=ParseMode.HTML
        )
        
        # Log to admin
        logger.info(f"Withdrawal request {withdrawal_id}: User {user['username']} - ${amount} to {network} {address}")
        
        # Log to payout logs
        if PAYOUT_LOGS_CHAT_ID and PAYOUT_LOGS_CHAT_ID.strip():
            try:
                memo_text_log = f"📝 Memo: {memo}" if memo and memo != '0' else "📝 Memo: -"
                log_message = (
                    f"💎 <b>Cryptocurrency Withdrawal Request</b>\n\n"
                    f"👤 <b>User:</b> {user['username']}\n"
                    f"🆔 <b>User ID:</b> {user['user_id']}\n"
                    f"📱 <b>Telegram ID:</b> {user['telegram_id']}\n"
                    f"💰 <b>Amount:</b> ${amount:.2f}\n"
                    f"🌐 <b>Network:</b> {network}\n"
                    f"📍 <b>Address:</b> <code>{address}</code>\n"
                    f"{memo_text_log}\n"
                    f"🆔 <b>Withdrawal ID:</b> {withdrawal_id}\n"
                    f"⏱ <b>Processing time:</b> up to {WITHDRAWAL_TIME_HOURS} hours"
                )
                await context.bot.send_message(
                    chat_id=int(PAYOUT_LOGS_CHAT_ID) if PAYOUT_LOGS_CHAT_ID.strip().lstrip('-').isdigit() else PAYOUT_LOGS_CHAT_ID,
                    text=log_message,
                    parse_mode=ParseMode.HTML
                )
            except Exception as e:
                logger.error(f"Error sending withdrawal log to payout logs: {e}")
        
        context.user_data.clear()
        return ConversationHandler.END


async def enter_crypto_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle crypto withdrawal details input"""
    text = update.message.text.strip()
    
    user = await check_user_auth(update, context)
    if not user:
        return ConversationHandler.END
    
    amount = context.user_data.get('withdrawal_amount', 0)
    
    # Parse input - expect format: address, USDT, network
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    if len(lines) < 3:
        await update.message.reply_text(
            "❌ <b>Invalid format!</b>\n\n"
            "Send your details in the following format:\n\n"
            "<b>Address</b>\n"
            "<b>USDT</b>\n"
            "<b>Network</b>\n\n"
            "Please try again:",
            reply_markup=profile_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return ENTER_CRYPTO_DETAILS
    
    address = lines[0]
    currency = lines[1].upper()
    network = lines[2].upper()
    
    # Validate network
    if network not in ['TON', 'TRC', 'ETH', 'BEP20']:
        await update.message.reply_text(
            f"❌ <b>Invalid network!</b>\n\n"
            f"Supported networks: TON, TRC, ETH, BEP20\n\n"
            f"Please try again:",
            reply_markup=profile_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return ENTER_CRYPTO_DETAILS
    
    # Validate address length
    if len(address) < 10:
        await update.message.reply_text(
            "❌ <b>Invalid address!</b>\n\n"
            "Address is too short. Please try again:",
            reply_markup=profile_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return ENTER_CRYPTO_DETAILS
    
    # Check balance again
    if amount > user['balance']:
        await update.message.reply_text(
            ERROR_INSUFFICIENT_BALANCE.format(balance=user['balance'], required=amount),
            reply_markup=profile_keyboard(),
            parse_mode=ParseMode.HTML
        )
        context.user_data.clear()
        return ConversationHandler.END
    
    # Create withdrawal request
    withdrawal_id = await db.create_withdrawal(
        user['user_id'],
        amount,
        'crypto',
        network,
        address,
        ''
    )
    
    # Save address if not exists
    await db.save_address(user['user_id'], network, address, '')
    
    # Show success message to user
    await update.message.reply_text(
        WITHDRAWAL_SUCCESS,
        reply_markup=None,
        parse_mode=ParseMode.HTML
    )
    
    # Log to payout logs with approval buttons
    if PAYOUT_LOGS_CHAT_ID and PAYOUT_LOGS_CHAT_ID.strip():
        try:
            log_message = (
                f"💸 <b>Withdrawal Request</b>\n\n"
                f"💳 <b>Withdrawal Method:</b> Crypto\n\n"
                f"👤 <b>User:</b> {user['username']}\n"
                f"🆔 <b>User ID:</b> {user['user_id']}\n"
                f"📱 <b>Telegram ID:</b> {user['telegram_id']}\n"
                f"💰 <b>Amount:</b> ${amount:.2f}\n"
                f"🆔 <b>Withdrawal ID:</b> {withdrawal_id}\n\n"
                f"📍 <b>Address:</b> <code>{address}</code>\n"
                f"💵 <b>Currency:</b> {currency}\n"
                f"🌐 <b>Network:</b> {network}"
            )
            await context.bot.send_message(
                chat_id=int(PAYOUT_LOGS_CHAT_ID) if PAYOUT_LOGS_CHAT_ID.strip().lstrip('-').isdigit() else PAYOUT_LOGS_CHAT_ID,
                text=log_message,
                reply_markup=withdrawal_approval_keyboard(withdrawal_id),
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            logger.error(f"Error sending crypto withdrawal log: {e}")
    
    context.user_data.clear()
    return ConversationHandler.END


async def cancel_withdrawal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel withdrawal process"""
    context.user_data.clear()
    
    if update.message:
        await update.message.reply_text(
            "❌ Withdrawal cancelled.",
            reply_markup=profile_keyboard()
        )
    
    return ConversationHandler.END


async def handle_withdrawal_approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle withdrawal approval"""
    query = update.callback_query
    await query.answer()
    
    # Check if user is admin
    if update.effective_user.id not in ADMIN_IDS:
        await query.answer("❌ Access denied!", show_alert=True)
        return
    
    withdrawal_id = int(query.data.split('_')[-1])
    
    # Get withdrawal info
    withdrawal = await db.get_withdrawal_by_id(withdrawal_id)
    if not withdrawal:
        await query.answer("❌ Withdrawal not found!", show_alert=True)
        return
    
    if withdrawal['status'] != 'pending':
        await query.answer("❌ Withdrawal already processed!", show_alert=True)
        return
    
    # Check method
    if withdrawal['method'] == 'cryptobot':
        # For CryptoBot - wait for receipt from admin
        # Store withdrawal_id in chat_data so receipt handler can find it
        chat_id = update.effective_chat.id
        if 'pending_cryptobot_receipts' not in context.chat_data:
            context.chat_data['pending_cryptobot_receipts'] = {}
        context.chat_data['pending_cryptobot_receipts'][withdrawal_id] = {
            'withdrawal_id': withdrawal_id,
            'telegram_id': withdrawal['telegram_id'],
            'approved_by': update.effective_user.id
        }
        
        # Edit message to show waiting for receipt
        try:
            await query.message.edit_reply_markup(reply_markup=None)
            await query.message.reply_text(
                f"⏳ <b>Waiting for receipt</b>\n\n"
                f"Please send the CryptoBot receipt (photo/document) in this chat.\n\n"
                f"Withdrawal ID: {withdrawal_id}",
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            logger.error(f"Error editing message: {e}")
        
        await query.answer("✅ Please send the receipt in this chat", show_alert=True)
        logger.info(f"Admin {update.effective_user.id} approved withdrawal {withdrawal_id} (CryptoBot - waiting for receipt)")
    
    elif withdrawal['method'] == 'crypto':
        # For Crypto - immediately complete and notify user
        await db.update_withdrawal_status(withdrawal_id, 'completed')
        
        # Move money from balance_on_withdrawal (already done, just mark as completed)
        # Actually, money is already moved to balance_on_withdrawal, so we just mark as completed
        
        # Send notification to user
        try:
            await context.bot.send_message(
                chat_id=withdrawal['telegram_id'],
                text=WITHDRAWAL_CRYPTO_COMPLETED.format(address=withdrawal['address']),
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            logger.error(f"Error sending notification to user {withdrawal['telegram_id']}: {e}")
        
        # Edit message to show completed
        try:
            await query.message.edit_reply_markup(reply_markup=None)
            await query.message.reply_text("✅ Withdrawal completed and user notified")
        except Exception as e:
            logger.error(f"Error editing message: {e}")
        
        await query.answer("✅ Withdrawal completed", show_alert=True)
        logger.info(f"Admin {update.effective_user.id} approved withdrawal {withdrawal_id} (Crypto - completed)")


async def handle_withdrawal_reject(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle withdrawal rejection"""
    query = update.callback_query
    await query.answer()
    
    # Check if user is admin
    if update.effective_user.id not in ADMIN_IDS:
        await query.answer("❌ Access denied!", show_alert=True)
        return
    
    withdrawal_id = int(query.data.split('_')[-1])
    
    # Get withdrawal info
    withdrawal = await db.get_withdrawal_by_id(withdrawal_id)
    if not withdrawal:
        await query.answer("❌ Withdrawal not found!", show_alert=True)
        return
    
    if withdrawal['status'] != 'pending':
        await query.answer("❌ Withdrawal already processed!", show_alert=True)
        return
    
    # Cancel withdrawal and return money
    success = await db.cancel_withdrawal(withdrawal_id)
    if not success:
        await query.answer("❌ Error cancelling withdrawal!", show_alert=True)
        return
    
    # Send notification to user
    try:
        await context.bot.send_message(
            chat_id=withdrawal['telegram_id'],
            text=WITHDRAWAL_REJECTED,
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Error sending rejection notification to user {withdrawal['telegram_id']}: {e}")
    
    # Edit message to show rejected
    try:
        await query.message.edit_reply_markup(reply_markup=None)
        await query.message.reply_text("❌ Withdrawal rejected and funds returned to user")
    except Exception as e:
        logger.error(f"Error editing message: {e}")
    
    await query.answer("❌ Withdrawal rejected", show_alert=True)
    logger.info(f"Admin {update.effective_user.id} rejected withdrawal {withdrawal_id}")


async def handle_cryptobot_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle CryptoBot receipt from admin (sent in payout_logs chat)"""
    # Check if user is admin
    if update.effective_user.id not in ADMIN_IDS:
        return
    
    # Check if there are pending CryptoBot receipts in this chat
    chat_id = update.effective_chat.id
    pending_receipts = context.chat_data.get('pending_cryptobot_receipts', {})
    
    if not pending_receipts:
        # No pending receipts, ignore
        return
    
    # Get the first pending receipt (or the only one)
    # In practice, there should be only one pending at a time
    withdrawal_id = None
    receipt_info = None
    
    for wid, info in pending_receipts.items():
        withdrawal_id = wid
        receipt_info = info
        break
    
    if not withdrawal_id or not receipt_info:
        return
    
    # Get withdrawal info to verify
    withdrawal = await db.get_withdrawal_by_id(withdrawal_id)
    if not withdrawal:
        # Remove invalid entry
        del context.chat_data['pending_cryptobot_receipts'][withdrawal_id]
        await update.message.reply_text("❌ Withdrawal not found!")
        return
    
    if withdrawal['method'] != 'cryptobot':
        # Remove invalid entry
        del context.chat_data['pending_cryptobot_receipts'][withdrawal_id]
        await update.message.reply_text("❌ This is not a CryptoBot withdrawal!")
        return
    
    if withdrawal['status'] != 'pending':
        # Remove already processed entry
        del context.chat_data['pending_cryptobot_receipts'][withdrawal_id]
        await update.message.reply_text("❌ Withdrawal already processed!")
        return
    
    # Update withdrawal status
    await db.update_withdrawal_status(withdrawal_id, 'completed')
    
    # Remove from pending
    del context.chat_data['pending_cryptobot_receipts'][withdrawal_id]
    
    # Send receipt to user (copy, not forward)
    try:
        # Send receipt message to user
        await context.bot.send_message(
            chat_id=receipt_info['telegram_id'],
            text=WITHDRAWAL_CRYPTOBOT_RECEIPT,
            parse_mode=ParseMode.HTML
        )
        
        # Send the receipt (photo/document/text) to user without forwarding
        if update.message.photo:
            # Get the largest photo
            photo = update.message.photo[-1]
            caption = update.message.caption if update.message.caption else None
            await context.bot.send_photo(
                chat_id=receipt_info['telegram_id'],
                photo=photo.file_id,
                caption=caption
            )
        elif update.message.document:
            caption = update.message.caption if update.message.caption else None
            await context.bot.send_document(
                chat_id=receipt_info['telegram_id'],
                document=update.message.document.file_id,
                caption=caption
            )
        elif update.message.text:
            # Send text message
            await context.bot.send_message(
                chat_id=receipt_info['telegram_id'],
                text=update.message.text
            )
    except Exception as e:
        logger.error(f"Error sending receipt to user {receipt_info['telegram_id']}: {e}")
        await update.message.reply_text(f"❌ Error sending receipt to user: {e}")
        return
    
    # Confirm to admin
    await update.message.reply_text("✅ Receipt sent to user successfully")
    logger.info(f"Admin {update.effective_user.id} sent receipt for withdrawal {withdrawal_id} to user {receipt_info['telegram_id']}")

