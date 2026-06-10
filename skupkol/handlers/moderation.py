"""Moderation handlers for session submissions"""

import os
import random
import hashlib
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode

from database import db
from config import MODERATION_CHAT_ID, ADMIN_IDS
from utils import extract_session_count
from handlers.auto_payout import schedule_payout
from handlers.profile import get_display_balance

logger = logging.getLogger(__name__)

# Conversation states
WAITING_FOR_COMPARISON_FILE = 1

# Store moderation data
moderation_data = {}  # submission_id -> {file_path, user_id, session_count, etc}


def is_admin(user_id: int) -> bool:
    """Check if user is admin"""
    return user_id in ADMIN_IDS


def calculate_processing_time(session_count: int) -> str:
    """Calculate estimated processing time based on session count"""
    from config import CHECK_TIME_PER_ACCOUNT_MIN, CHECK_TIME_PER_ACCOUNT_MAX, CHECK_TIME_PER_ACCOUNT_BULK_MIN, CHECK_TIME_PER_ACCOUNT_BULK_MAX
    
    # Check if fast mode is enabled (1 minute per account)
    is_fast_mode = (CHECK_TIME_PER_ACCOUNT_MIN == 1.0 and CHECK_TIME_PER_ACCOUNT_MAX == 1.0 and 
                    CHECK_TIME_PER_ACCOUNT_BULK_MIN == 1.0 and CHECK_TIME_PER_ACCOUNT_BULK_MAX == 1.0)
    
    if is_fast_mode:
        # Fast mode: always 1 minute total regardless of session count
        return "1 minute"
    
    # Normal mode: calculate based on session count
    if session_count <= 6:
        # For small batches (up to 6 sessions), use fixed time: 2-2.5 hours total
        min_time = 120  # 2 hours in minutes
        max_time = 150  # 2.5 hours in minutes
        return f"{min_time / 60:.1f}-{max_time / 60:.1f} hours"
    else:
        # Use bulk time settings
        min_time = session_count * CHECK_TIME_PER_ACCOUNT_BULK_MIN  # minutes
        max_time = session_count * CHECK_TIME_PER_ACCOUNT_BULK_MAX  # minutes
        # Convert to hours if needed
        if min_time < 60:
            return f"{int(min_time)}-{int(max_time)} minutes"
        else:
            min_hours = min_time / 60
            max_hours = max_time / 60
            return f"{min_hours:.1f}-{max_hours:.1f} hours"


async def forward_to_moderation_chat(context: ContextTypes.DEFAULT_TYPE, submission_id: int, 
                                     user: dict, file_path: str, session_count: int):
    """Forward submission to moderation chat"""
    logger.info(f"forward_to_moderation_chat called: submission_id={submission_id}, file_path={file_path}, session_count={session_count}, MODERATION_CHAT_ID={MODERATION_CHAT_ID}")
    try:
        # Check if file exists
        if not os.path.exists(file_path):
            logger.error(f"File does not exist: {file_path}")
            raise FileNotFoundError(f"File does not exist: {file_path}")
        
        processing_time = calculate_processing_time(session_count)
        logger.info(f"Processing time calculated: {processing_time}")
        
        # Store moderation data
        moderation_data[submission_id] = {
            'file_path': file_path,
            'user_id': user['user_id'],
            'telegram_id': user['telegram_id'],
            'session_count': session_count,
            'processing_time': processing_time,
            'username': user['username']
        }
        logger.info(f"Stored moderation data for submission {submission_id}")
        
        # Calculate display balance
        display_balance = get_display_balance(user['balance'], user.get('balance_on_withdrawal', 0))
        
        # Get full user info
        user_info = f"""
🔔 <b>New Session Submission</b>

👤 <b>User:</b> {user['username']}
🆔 <b>User ID:</b> {user['user_id']}
📱 <b>Telegram ID:</b> {user['telegram_id']}
🔐 <b>Login:</b> <code>{user['username']}</code>

💰 <b>Balance:</b> ${display_balance:.2f}
📊 <b>Total Sessions Submitted (all time):</b> {user['total_sessions_submitted']}
✅ <b>Valid Sessions (all time):</b> {user['valid_sessions']}
❌ <b>Invalid Sessions (all time):</b> {user['invalid_sessions']}
💵 <b>Total Earned:</b> ${user['total_earned']:.2f}
📋 <b>Status:</b> {user['status']}

━━━━━━━━━━━━━━━━
📦 <b>Sessions in this file:</b> {session_count}
⏱ <b>Estimated processing time:</b> {processing_time}
<i>Note: Validation results for this file will be shown after verification</i>
"""
        
        keyboard = [
            [InlineKeyboardButton("🔍 Automatic Verification", callback_data=f"moderation_auto_verify_{submission_id}")]
        ]
        
        logger.info(f"Attempting to send document to MODERATION_CHAT_ID={MODERATION_CHAT_ID}")
        with open(file_path, 'rb') as f:
            result = await context.bot.send_document(
                chat_id=MODERATION_CHAT_ID,
                document=f,
                caption=user_info,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode=ParseMode.HTML
            )
            logger.info(f"Document sent successfully! Message ID: {result.message_id}")
        
        # Store message_id and chat_id for refresh functionality
        moderation_data[submission_id]['original_message_id'] = result.message_id
        moderation_data[submission_id]['original_chat_id'] = result.chat_id
        
        logger.info(f"Forwarded submission {submission_id} to moderation chat")
    except Exception as e:
        logger.error(f"Error forwarding to moderation chat: {e}", exc_info=True)
        raise  # Re-raise to see error in calling function


async def moderation_auto_verify(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle automatic verification button"""
    if not is_admin(update.effective_user.id):
        await update.callback_query.answer("❌ Access denied!", show_alert=True)
        return ConversationHandler.END
    
    query = update.callback_query
    await query.answer()
    
    try:
        submission_id = int(query.data.split('_')[-1])
        logger.info(f"Auto verify button pressed for submission {submission_id} by admin {update.effective_user.id}")
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing submission_id from callback: {query.data}, error: {e}")
        await query.answer("❌ Error parsing submission ID!", show_alert=True)
        return ConversationHandler.END
    
    if submission_id not in moderation_data:
        logger.warning(f"Submission {submission_id} not found in moderation_data")
        await query.answer("❌ Submission not found!", show_alert=True)
        return ConversationHandler.END
    
    # Ask admin to send comparison file
    session_count = moderation_data[submission_id]['session_count']
    message_text = (
        "📤 Automatic Verification\n\n"
        f"Submission ID: {submission_id}\n"
        f"Sessions: {session_count}\n\n"
        "Please send the comparison file:"
    )
    
    try:
        await query.edit_message_text(
            message_text,
            parse_mode=ParseMode.HTML
        )
        logger.info(f"Message edited successfully for submission {submission_id}")
    except Exception as e:
        logger.error(f"Error editing message: {e}")
        try:
            await query.message.reply_text(
                message_text,
                parse_mode=ParseMode.HTML
            )
            logger.info(f"New message sent for submission {submission_id}")
        except Exception as e2:
            logger.error(f"Error sending new message: {e2}")
    
    # Set context data BEFORE returning state
    context.user_data['moderation_submission_id'] = submission_id
    context.user_data['moderation_waiting_file'] = True
    
    logger.info(f"Set moderation state for submission {submission_id}, waiting for file from admin {update.effective_user.id}")
    logger.info(f"Context user_data keys: {list(context.user_data.keys())}")
    logger.info(f"Returning state: WAITING_FOR_COMPARISON_FILE = {WAITING_FOR_COMPARISON_FILE}")
    
    return WAITING_FOR_COMPARISON_FILE


async def handle_comparison_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle comparison file from admin"""
    # Determine message type
    message_type = 'None'
    if update.message:
        if update.message.document:
            message_type = 'document'
        elif update.message.photo:
            message_type = 'photo'
        elif update.message.text:
            message_type = 'text'
        else:
            message_type = 'other'
    
    logger.info(f"handle_comparison_file called by user {update.effective_user.id}, message type: {message_type}")
    
    if not is_admin(update.effective_user.id):
        logger.warning(f"Non-admin user {update.effective_user.id} tried to send comparison file")
        return ConversationHandler.END
    
    logger.info(f"Received message from admin {update.effective_user.id}, checking if waiting for file or custom reason")
    logger.info(f"Context user_data: {context.user_data}")
    
    # Check if waiting for custom rejection reason (text message)
    if context.user_data.get('moderation_waiting_custom_reason'):
        logger.info("Waiting for custom rejection reason, handling...")
        return await handle_custom_rejection_reason(update, context)
    
    # Check if waiting for comparison file
    if not context.user_data.get('moderation_waiting_file'):
        logger.warning(f"Admin {update.effective_user.id} sent file but not waiting for file. Context: {context.user_data}")
        await update.message.reply_text("❌ You are not in a verification process. Please click 'Automatic Verification' button first.")
        return ConversationHandler.END
    
    submission_id = context.user_data.get('moderation_submission_id')
    if not submission_id or submission_id not in moderation_data:
        logger.error(f"Submission {submission_id} not found in moderation_data. Available: {list(moderation_data.keys())}")
        await update.message.reply_text("❌ Error! Please start verification again.")
        context.user_data.pop('moderation_submission_id', None)
        context.user_data.pop('moderation_waiting_file', None)
        return ConversationHandler.END
    
    # Check for document or photo
    file = None
    file_name = None
    
    if update.message.document:
        file = update.message.document
        file_name = file.file_name
        logger.info(f"Received document: {file_name}, file_id: {file.file_id}")
    elif update.message.photo:
        # Handle photo (take largest)
        file = update.message.photo[-1]
        file_name = f"photo_{submission_id}.jpg"
        logger.info(f"Received photo, file_id: {file.file_id}")
    else:
        logger.warning(f"Message has no document or photo from user {update.effective_user.id}")
        await update.message.reply_text("❌ Please send a file (document or photo)!")
        return WAITING_FOR_COMPARISON_FILE
    
    # Download comparison file
    comparison_file = await context.bot.get_file(file.file_id)
    
    # Save comparison file temporarily
    temp_dir = os.path.join('temp', 'moderation')
    os.makedirs(temp_dir, exist_ok=True)
    comparison_path = os.path.join(temp_dir, f"comparison_{submission_id}_{file_name}")
    await comparison_file.download_to_drive(comparison_path)
    
    # Compare files by their contents (session names)
    original_path = moderation_data[submission_id]['file_path']
    original_session_count = moderation_data[submission_id]['session_count']
    
    # Compare session files by contents
    are_identical, valid_sessions, invalid_sessions, actual_original_count, invalid_sessions_list = await compare_session_files(
        original_path, comparison_path
    )
    
    # Clean up comparison file
    try:
        os.remove(comparison_path)
    except:
        pass
    
    # Show comparison result with session counts
    if are_identical and invalid_sessions == 0:
        result_text = (
            f"✅ <b>Files are 100% identical</b>\n\n"
            f"📊 <b>Valid sessions:</b> {valid_sessions}\n"
            f"❌ <b>Invalid sessions:</b> {invalid_sessions}"
        )
        invalid_archive_path = None
    else:
        result_text = (
            f"⚠️ <b>Files have differences / Files are different</b>\n\n"
            f"📊 <b>Valid sessions:</b> {valid_sessions}\n"
            f"❌ <b>Invalid sessions:</b> {invalid_sessions}\n"
            f"📦 <b>Total submitted:</b> {actual_original_count}"
        )
        
        # Create archive with invalid sessions
        if invalid_sessions_list:
            temp_dir = os.path.join('temp', 'moderation')
            os.makedirs(temp_dir, exist_ok=True)
            invalid_archive_path = os.path.join(temp_dir, f"invalid_sessions_{submission_id}.zip")
            if create_invalid_sessions_archive(invalid_sessions_list, invalid_archive_path):
                moderation_data[submission_id]['invalid_archive_path'] = invalid_archive_path
            else:
                invalid_archive_path = None
        else:
            invalid_archive_path = None
    
    # Store session counts and invalid sessions list for later use
    moderation_data[submission_id]['valid_sessions'] = valid_sessions
    moderation_data[submission_id]['invalid_sessions'] = invalid_sessions
    moderation_data[submission_id]['invalid_sessions_list'] = invalid_sessions_list
    
    keyboard = [
        [
            InlineKeyboardButton("✅ Accept", callback_data=f"moderation_accept_{submission_id}"),
            InlineKeyboardButton("❌ Reject", callback_data=f"moderation_reject_{submission_id}")
        ]
    ]
    
    # Send message with or without file
    result_message = None
    if invalid_archive_path and os.path.exists(invalid_archive_path):
        try:
            with open(invalid_archive_path, 'rb') as f:
                result_message = await update.message.reply_document(
                    document=f,
                    filename=f"invalid_sessions_{submission_id}.zip",
                    caption=result_text,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode=ParseMode.HTML
                )
        except Exception as e:
            logger.error(f"Error sending invalid sessions archive: {e}")
            result_message = await update.message.reply_text(
                result_text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode=ParseMode.HTML
            )
        finally:
            # Clean up archive file after sending
            try:
                os.remove(invalid_archive_path)
            except:
                pass
    else:
        result_message = await update.message.reply_text(
            result_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=ParseMode.HTML
        )
    
    # Store message_id for later button removal
    if result_message:
        moderation_data[submission_id]['result_message_id'] = result_message.message_id
        moderation_data[submission_id]['result_chat_id'] = result_message.chat_id
    
    context.user_data.pop('moderation_submission_id', None)
    context.user_data.pop('moderation_waiting_file', None)
    
    return ConversationHandler.END


async def refresh_time_remaining(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Refresh time remaining for accepted submission"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.answer("❌ Access denied!", show_alert=True)
        return
    
    try:
        submission_id = int(query.data.split('_')[-1])
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing submission_id from callback_data {query.data}: {e}")
        await query.answer("❌ Error parsing submission ID", show_alert=True)
        return
    
    logger.info(f"Refreshing time for submission {submission_id}")
    
    # Try to get from moderation_data first
    data = moderation_data.get(submission_id)
    
    # Get payout_id and scheduled_at
    payout_id = None
    scheduled_at = None
    
    if data:
        payout_id = data.get('payout_id')
        scheduled_at = data.get('scheduled_at')
    
    # Always refresh from database to get current time (more reliable)
    if payout_id:
        payout = await db.get_payout_by_id(payout_id)
        if payout:
            scheduled_at = payout.get('scheduled_at')
            logger.info(f"Got scheduled_at from database: {scheduled_at} (type: {type(scheduled_at)})")
        else:
            logger.warning(f"Payout {payout_id} not found in database")
    else:
        # Try to get payout by submission_id from database
        logger.info(f"No payout_id in moderation_data, searching by submission_id {submission_id}")
        try:
            import aiosqlite
            async with aiosqlite.connect(db.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                cursor = await conn.execute('''
                    SELECT * FROM scheduled_payouts 
                    WHERE submission_id = ? AND processed = 0
                    ORDER BY payout_id DESC
                    LIMIT 1
                ''', (submission_id,))
                row = await cursor.fetchone()
                if row:
                    payout = dict(row)
                    scheduled_at = payout.get('scheduled_at')
                    payout_id = payout.get('payout_id')
                    logger.info(f"Found payout {payout_id} by submission_id, scheduled_at: {scheduled_at}")
        except Exception as e:
            logger.error(f"Error querying payout by submission_id: {e}", exc_info=True)
    
    # If still no data, try to get submission info from database
    if not data:
        try:
            import aiosqlite
            async with aiosqlite.connect(db.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                cursor = await conn.execute('''
                    SELECT s.*, u.username, u.telegram_id 
                    FROM session_submissions s
                    JOIN users u ON s.user_id = u.user_id
                    WHERE s.submission_id = ?
                ''', (submission_id,))
                row = await cursor.fetchone()
                if row:
                    submission = dict(row)
                else:
                    await query.answer("❌ Submission not found!", show_alert=True)
                    return
        except Exception as e:
            logger.error(f"Error getting submission from database: {e}", exc_info=True)
            await query.answer("❌ Error getting submission data!", show_alert=True)
            return
    
    if not scheduled_at:
        logger.error(f"No scheduled_at found for submission {submission_id}")
        await query.answer("❌ Time not scheduled yet", show_alert=True)
        return
    
    # Calculate time remaining
    from handlers.auto_payout import format_time_remaining
    time_remaining = format_time_remaining(scheduled_at)
    logger.info(f"Time remaining calculated: {time_remaining}")
    
    # Update message with new time
    if data:
        # Try to get result_message_id from comparison result, or use original submission message
        result_message_id = data.get('result_message_id') or data.get('original_message_id')
        result_chat_id = data.get('result_chat_id') or data.get('original_chat_id')
        username = data.get('username', 'Unknown')
        session_count = data.get('session_count', 0)
        processing_time = data.get('processing_time', 'Unknown')
    else:
        # Get from submission if not in moderation_data
        # submission was already fetched above
        result_message_id = None
        result_chat_id = None
        username = submission.get('username', 'Unknown')
        session_count = submission.get('total_accounts', 0)  # Use total_accounts from submission
        processing_time = "Unknown"
    
    if not result_message_id or not result_chat_id:
        logger.warning(f"No result_message_id or result_chat_id for submission {submission_id}")
        logger.info(f"Available keys in moderation_data: {list(data.keys()) if data else 'No data'}")
        # Try to use the message from the callback query itself
        if query and query.message:
            result_message_id = query.message.message_id
            result_chat_id = query.message.chat_id
            logger.info(f"Using callback query message: message_id={result_message_id}, chat_id={result_chat_id}")
        else:
            await query.answer(f"⏱ {time_remaining}", show_alert=False)
            return
    
    message_text = (
        f"✅ <b>Accepted</b>\n\n"
        f"Submission ID: {submission_id}\n"
        f"User: {username}\n"
        f"Sessions: {session_count}\n"
        f"Processing time: {processing_time}\n"
        f"⏱ Time remaining: {time_remaining}"
    )
    
    refresh_keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Refresh time", callback_data=f"refresh_time_{submission_id}")]
    ])
    
    try:
        logger.info(f"Attempting to edit message {result_message_id} in chat {result_chat_id} for submission {submission_id}")
        # Try to edit message text
        await context.bot.edit_message_text(
            chat_id=result_chat_id,
            message_id=result_message_id,
            text=message_text,
            parse_mode=ParseMode.HTML,
            reply_markup=refresh_keyboard
        )
        logger.info(f"Successfully updated time for submission {submission_id}")
    except Exception as e:
        logger.warning(f"Error editing message text: {e}, trying caption...")
        # If message has a file, edit caption instead
        try:
            await context.bot.edit_message_caption(
                chat_id=result_chat_id,
                message_id=result_message_id,
                caption=message_text,
                parse_mode=ParseMode.HTML,
                reply_markup=refresh_keyboard
            )
            logger.info(f"Successfully updated caption for submission {submission_id}")
        except Exception as e2:
            logger.error(f"Error refreshing time for submission {submission_id}: {e2}", exc_info=True)
            # Try to just update the reply markup
            try:
                await context.bot.edit_message_reply_markup(
                    chat_id=result_chat_id,
                    message_id=result_message_id,
                    reply_markup=refresh_keyboard
                )
                # Send new message with updated time
                await query.message.reply_text(
                    f"⏱ <b>Time remaining:</b> {time_remaining}",
                    parse_mode=ParseMode.HTML
                )
                logger.info(f"Sent new message with time for submission {submission_id}")
            except Exception as e3:
                logger.error(f"Error updating reply markup: {e3}")
                await query.answer(f"⏱ {time_remaining}", show_alert=False)


def extract_session_data(file_path: str) -> dict:
    """
    Extract session files from archive with their data and hashes
    Returns: dict {session_filename: {'hash': md5_hash, 'data': bytes, 'original_name': str}}
    """
    import zipfile
    import os
    
    file_ext = os.path.splitext(file_path)[1].lower()
    session_data = {}
    
    def calculate_file_hash(file_data: bytes) -> str:
        """Calculate MD5 hash of file data"""
        hash_md5 = hashlib.md5()
        hash_md5.update(file_data)
        return hash_md5.hexdigest()
    
    if file_ext == '.session':
        # Single session file - read and hash it
        try:
            with open(file_path, 'rb') as f:
                file_data = f.read()
            session_name = os.path.basename(file_path).lower()
            original_name = os.path.basename(file_path)
            session_data[session_name] = {
                'hash': calculate_file_hash(file_data),
                'data': file_data,
                'original_name': original_name
            }
        except Exception as e:
            logger.error(f"Error reading session file: {e}")
    elif file_ext == '.zip':
        try:
            with zipfile.ZipFile(file_path, 'r') as zip_ref:
                for name in zip_ref.namelist():
                    if name.lower().endswith('.session'):
                        try:
                            # Read session file from archive
                            file_data = zip_ref.read(name)
                            session_name = os.path.basename(name).lower()
                            original_name = os.path.basename(name)
                            session_data[session_name] = {
                                'hash': calculate_file_hash(file_data),
                                'data': file_data,
                                'original_name': original_name
                            }
                        except Exception as e:
                            logger.error(f"Error reading session {name} from zip: {e}")
        except Exception as e:
            logger.error(f"Error extracting sessions from zip: {e}")
    elif file_ext == '.rar':
        try:
            import rarfile
            with rarfile.RarFile(file_path, 'r') as rar_ref:
                for name in rar_ref.namelist():
                    if name.lower().endswith('.session'):
                        try:
                            # Read session file from archive
                            file_data = rar_ref.read(name)
                            session_name = os.path.basename(name).lower()
                            original_name = os.path.basename(name)
                            session_data[session_name] = {
                                'hash': calculate_file_hash(file_data),
                                'data': file_data,
                                'original_name': original_name
                            }
                        except Exception as e:
                            logger.error(f"Error reading session {name} from rar: {e}")
        except ImportError:
            logger.warning("rarfile not installed, cannot extract from RAR")
        except Exception as e:
            logger.error(f"Error extracting sessions from rar: {e}")
    
    return session_data


async def compare_session_files(original_path: str, comparison_path: str) -> tuple:
    """
    Compare session files by their contents (MD5 hashes of .session files)
    Returns: (are_identical: bool, valid_count: int, invalid_count: int, original_count: int, invalid_sessions: list)
    where invalid_sessions is a list of dicts with 'name' and 'data' keys
    """
    try:
        # Extract session data from both files
        original_sessions = extract_session_data(original_path)
        comparison_sessions = extract_session_data(comparison_path)
        
        original_count = len(original_sessions)
        comparison_count = len(comparison_sessions)
        
        # Create sets of hashes for comparison
        comparison_hash_set = {data['hash'] for data in comparison_sessions.values()}
        
        # Find sessions that match by hash (valid)
        # A session is valid if its hash exists in comparison file
        valid_count = 0
        invalid_count = 0
        invalid_sessions_list = []
        
        for session_name, session_info in original_sessions.items():
            if session_info['hash'] in comparison_hash_set:
                valid_count += 1
            else:
                invalid_count += 1
                invalid_sessions_list.append({
                    'name': session_info['original_name'],
                    'data': session_info['data']
                })
        
        # Files are identical if all sessions match by hash
        original_hash_set = {data['hash'] for data in original_sessions.values()}
        are_identical = (invalid_count == 0 and original_count == comparison_count and 
                        original_hash_set == comparison_hash_set)
        
        logger.info(f"Session comparison by content: original={original_count}, comparison={comparison_count}, "
                   f"valid={valid_count}, invalid={invalid_count}, identical={are_identical}")
        
        return are_identical, valid_count, invalid_count, original_count, invalid_sessions_list
        
    except Exception as e:
        logger.error(f"Error comparing session files: {e}", exc_info=True)
        # Fallback: compare by count
        original_count = extract_session_count(original_path)
        comparison_count = extract_session_count(comparison_path)
        valid_count = min(original_count, comparison_count)
        invalid_count = max(0, original_count - comparison_count)
        are_identical = (original_count == comparison_count and invalid_count == 0)
        return are_identical, valid_count, invalid_count, original_count, []


def create_invalid_sessions_archive(invalid_sessions: list, output_path: str) -> bool:
    """Create a ZIP archive with invalid session files"""
    import zipfile
    
    if not invalid_sessions:
        return False
    
    try:
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zip_ref:
            for session in invalid_sessions:
                zip_ref.writestr(session['name'], session['data'])
        logger.info(f"Created invalid sessions archive with {len(invalid_sessions)} sessions")
        return True
    except Exception as e:
        logger.error(f"Error creating invalid sessions archive: {e}")
        return False


async def moderation_accept(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle accept button"""
    if not is_admin(update.effective_user.id):
        await update.callback_query.answer("❌ Access denied!", show_alert=True)
        return
    
    query = update.callback_query
    await query.answer()
    
    submission_id = int(query.data.split('_')[-1])
    
    if submission_id not in moderation_data:
        await query.answer("❌ Submission not found!", show_alert=True)
        return
    
    data = moderation_data[submission_id]
    
    # Save result_message_id and result_chat_id from the message with Accept button
    # This is needed for refresh functionality if comparison wasn't done
    if not data.get('result_message_id') or not data.get('result_chat_id'):
        if query.message:
            data['result_message_id'] = query.message.message_id
            data['result_chat_id'] = query.message.chat_id
            logger.info(f"Saved result_message_id={query.message.message_id} and result_chat_id={query.message.chat_id} for submission {submission_id}")
    
    # Get valid/invalid session counts (if available from comparison)
    valid_sessions = data.get('valid_sessions', data['session_count'])
    invalid_sessions = data.get('invalid_sessions', 0)
    
    # Update submission status
    try:
        await db.update_submission_status(submission_id, 'accepted')
    except Exception as e:
        logger.error(f"Error updating submission status: {e}")
    
    # Notify user
    message_text = (
        f"✅ <b>Sessions accepted for processing</b>\n\n"
        f"📊 <b>Valid sessions:</b> {valid_sessions}\n"
    )
    if invalid_sessions > 0:
        message_text += f"❌ <b>Invalid sessions:</b> {invalid_sessions}\n"
    # Format processing time: replace "2-2.5 hours" with "~2 hours" for display
    processing_time_display = data['processing_time'].replace("2-2.5 hours", "~2 hours")
    message_text += f"\n⏱ <b>Estimated processing time:</b> {processing_time_display}"
    
    try:
        # Send message with or without invalid sessions archive
        invalid_archive_path = data.get('invalid_archive_path')
        invalid_sessions_list = data.get('invalid_sessions_list', [])
        
        # Create archive if we have invalid sessions but no archive path
        if invalid_sessions > 0 and invalid_sessions_list and (not invalid_archive_path or not os.path.exists(invalid_archive_path)):
            temp_dir = os.path.join('temp', 'moderation')
            os.makedirs(temp_dir, exist_ok=True)
            invalid_archive_path = os.path.join(temp_dir, f"invalid_sessions_{submission_id}_user.zip")
            if create_invalid_sessions_archive(invalid_sessions_list, invalid_archive_path):
                logger.info(f"Created invalid sessions archive for user: {invalid_archive_path}")
            else:
                invalid_archive_path = None
        
        if invalid_sessions > 0 and invalid_archive_path and os.path.exists(invalid_archive_path):
            # Send message with archive
            try:
                with open(invalid_archive_path, 'rb') as f:
                    await context.bot.send_document(
                        chat_id=data['telegram_id'],
                        document=f,
                        filename="invalid_sessions.zip",
                        caption=message_text,
                        parse_mode=ParseMode.HTML
                    )
                # Clean up archive after sending
                try:
                    os.remove(invalid_archive_path)
                except:
                    pass
            except Exception as e:
                logger.error(f"Error sending archive to user: {e}")
                # Fallback: send text message only
                await context.bot.send_message(
                    chat_id=data['telegram_id'],
                    text=message_text,
                    parse_mode=ParseMode.HTML
                )
        else:
            # Send text message only
            await context.bot.send_message(
                chat_id=data['telegram_id'],
                text=message_text,
                parse_mode=ParseMode.HTML
            )
    except Exception as e:
        logger.error(f"Error sending message to user: {e}")
    
    # Schedule automatic payout
    payout_id = None
    scheduled_at = None
    try:
        payout_id, scheduled_at = await schedule_payout(
            context, submission_id, data['user_id'], data['telegram_id'],
            valid_sessions, data['processing_time']
        )
        if payout_id:
            # Store payout info in moderation_data for refresh functionality
            data['payout_id'] = payout_id
            data['scheduled_at'] = scheduled_at
    except Exception as e:
        logger.error(f"Error scheduling payout: {e}")
    
    # Calculate time remaining
    from handlers.auto_payout import format_time_remaining
    time_remaining = format_time_remaining(scheduled_at) if scheduled_at else "Calculating..."
    
    # Update admin message with refresh button
    # Try to update the result message (the one with comparison results)
    # If not available, use original submission message
    result_message_id = data.get('result_message_id') or data.get('original_message_id')
    result_chat_id = data.get('result_chat_id') or data.get('original_chat_id')
    
    # Create refresh button
    refresh_keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Refresh time", callback_data=f"refresh_time_{submission_id}")]
    ])
    
    if result_message_id and result_chat_id:
        message_text = (
            f"✅ <b>Accepted</b>\n\n"
            f"Submission ID: {submission_id}\n"
            f"User: {data['username']}\n"
            f"Sessions: {data['session_count']}\n"
            f"Processing time: {data['processing_time']}\n"
            f"⏱ Time remaining: {time_remaining}"
        )
        
        try:
            # Try to edit message text (if it's a text message)
            await context.bot.edit_message_text(
                chat_id=result_chat_id,
                message_id=result_message_id,
                text=message_text,
                parse_mode=ParseMode.HTML,
                reply_markup=refresh_keyboard
            )
        except Exception as e:
            # If message has a file, edit caption instead
            try:
                await context.bot.edit_message_caption(
                    chat_id=result_chat_id,
                    message_id=result_message_id,
                    caption=message_text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=refresh_keyboard
                )
            except Exception as e2:
                logger.error(f"Error updating message after accept: {e2}")
                # Fallback: just remove buttons
                try:
                    await context.bot.edit_message_reply_markup(
                        chat_id=result_chat_id,
                        message_id=result_message_id,
                        reply_markup=None
                    )
                except:
                    pass
    else:
        # Fallback: try to edit current message
        try:
            await query.edit_message_reply_markup(reply_markup=None)
        except:
            pass
    
    # Clean up
    moderation_data.pop(submission_id, None)


async def moderation_reject(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle reject button - show rejection reason options"""
    if not is_admin(update.effective_user.id):
        await update.callback_query.answer("❌ Access denied!", show_alert=True)
        return
    
    query = update.callback_query
    await query.answer()
    
    submission_id = int(query.data.split('_')[-1])
    
    if submission_id not in moderation_data:
        await query.answer("❌ Submission not found!", show_alert=True)
        return
    
    # Generate random error code
    error_code = random.randint(100, 999)
    
    keyboard = [
        [InlineKeyboardButton("❌ Daily limit exceeded", callback_data=f"moderation_reject_reason_{submission_id}_daily_limit")],
        [InlineKeyboardButton(f"❌ Unknown error #{error_code}\nContact owner", callback_data=f"moderation_reject_reason_{submission_id}_error_{error_code}")],
        [InlineKeyboardButton("✏️ Custom reason", callback_data=f"moderation_reject_reason_{submission_id}_custom")]
    ]
    
    # Try to edit message text (if it's a text message)
    try:
        await query.edit_message_text(
            "❌ <b>Reject Submission</b>\n\n"
            f"Submission ID: {submission_id}\n\n"
            "Select rejection reason:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        # If message has a file, edit caption instead
        try:
            await query.edit_message_caption(
                caption="❌ <b>Reject Submission</b>\n\n"
                       f"Submission ID: {submission_id}\n\n"
                       "Select rejection reason:",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode=ParseMode.HTML
            )
        except Exception as e2:
            logger.error(f"Error editing message for reject: {e2}")
            await query.answer("❌ Error updating message!", show_alert=True)
            return
    
    # Store error code
    moderation_data[submission_id]['error_code'] = error_code


async def moderation_reject_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle rejection reason selection"""
    if not is_admin(update.effective_user.id):
        await update.callback_query.answer("❌ Access denied!", show_alert=True)
        return
    
    query = update.callback_query
    await query.answer()
    
    logger.info(f"moderation_reject_reason called with callback_data: {query.data}")
    
    # Parse callback_data: moderation_reject_reason_{submission_id}_{reason_type} or
    # moderation_reject_reason_{submission_id}_error_{error_code}
    # Remove prefix "moderation_reject_reason_"
    callback_data = query.data.replace('moderation_reject_reason_', '')
    parts = callback_data.split('_')
    logger.info(f"Parsed parts after removing prefix: {parts}")
    
    if len(parts) < 2:
        logger.error(f"Invalid callback_data format: {query.data}")
        await query.answer("❌ Error parsing callback data!", show_alert=True)
        return
    
    submission_id = int(parts[0])
    
    if submission_id not in moderation_data:
        logger.error(f"Submission {submission_id} not found in moderation_data")
        await query.answer("❌ Submission not found!", show_alert=True)
        return
    
    data = moderation_data[submission_id]
    reason_text = None
    reason_type = None
    
    # Determine reason type
    if len(parts) >= 2 and parts[1] == 'daily' and len(parts) >= 3 and parts[2] == 'limit':
        reason_type = 'daily_limit'
        reason_text = "You have exceeded the daily limit"
    elif len(parts) >= 2 and parts[1] == 'error':
        reason_type = 'error'
        error_code = parts[2] if len(parts) > 2 else data.get('error_code', '000')
        reason_text = f"Unknown error #{error_code}\nContact owner"
    elif len(parts) >= 2 and parts[1] == 'custom':
        reason_type = 'custom'
        # Ask admin to type custom reason
        logger.info(f"Custom reason selected for submission {submission_id}")
        try:
            await query.edit_message_text(
                "✏️ <b>Custom Rejection Reason</b>\n\n"
                f"Submission ID: {submission_id}\n\n"
                "Please type the rejection reason:",
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            logger.error(f"Error editing message for custom reason: {e}")
            try:
                await query.edit_message_caption(
                    caption="✏️ <b>Custom Rejection Reason</b>\n\n"
                           f"Submission ID: {submission_id}\n\n"
                           "Please type the rejection reason:",
                    parse_mode=ParseMode.HTML
                )
            except Exception as e2:
                logger.error(f"Error editing caption for custom reason: {e2}")
        
        # Set context data for custom reason
        context.user_data['moderation_rejecting_submission_id'] = submission_id
        context.user_data['moderation_waiting_custom_reason'] = True
        logger.info(f"Set moderation_waiting_custom_reason=True for submission {submission_id}")
        logger.info(f"Context user_data keys: {list(context.user_data.keys())}")
        
        # Return state to enter ConversationHandler
        # This will work if moderation_reject_reason is added as entry_point for custom reason
        return WAITING_FOR_COMPARISON_FILE
    else:
        logger.error(f"Unknown reason type in callback_data: {query.data}")
        await query.answer("❌ Unknown reason type!", show_alert=True)
        return
    
    # If we get here, reason_text should be set (not custom)
    if not reason_text:
        logger.error(f"reason_text not set for callback_data: {query.data}")
        await query.answer("❌ Error determining rejection reason!", show_alert=True)
        return
    
    logger.info(f"Processing rejection: submission_id={submission_id}, reason_type={reason_type}, reason_text={reason_text}")
    
    # Send rejection to user
    try:
        await context.bot.send_message(
            chat_id=data['telegram_id'],
            text=f"❌ <b>Sessions Rejected</b>\n\n{reason_text}",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Error sending rejection to user: {e}")
    
    # Update submission status
    try:
        await db.update_submission_status(submission_id, 'rejected')
    except Exception as e:
        logger.error(f"Error updating submission status: {e}")
    
    # Update admin message - remove buttons from result message
    # First, update the current message (selection reason message)
    try:
        await query.edit_message_text(
            f"❌ <b>Rejected</b>\n\n"
            f"Submission ID: {submission_id}\n"
            f"User: {data['username']}\n"
            f"Reason: {reason_text}",
            parse_mode=ParseMode.HTML
        )
    except:
        pass
    
    # Also remove buttons from the original result message (if it exists)
    result_message_id = data.get('result_message_id')
    result_chat_id = data.get('result_chat_id')
    
    if result_message_id and result_chat_id:
        try:
            # Just remove buttons from result message
            await context.bot.edit_message_reply_markup(
                chat_id=result_chat_id,
                message_id=result_message_id,
                reply_markup=None
            )
        except Exception as e:
            logger.error(f"Error removing buttons from result message: {e}")
    
    # Clean up
    moderation_data.pop(submission_id, None)
    context.user_data.pop('moderation_rejecting_submission_id', None)
    context.user_data.pop('moderation_waiting_custom_reason', None)
    
    return ConversationHandler.END


async def handle_custom_rejection_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle custom rejection reason text from admin"""
    logger.info(f"handle_custom_rejection_reason called by user {update.effective_user.id}")
    
    if not is_admin(update.effective_user.id):
        logger.warning(f"Non-admin user {update.effective_user.id} tried to send custom rejection reason")
        return ConversationHandler.END
    
    if not context.user_data.get('moderation_waiting_custom_reason'):
        logger.warning(f"User {update.effective_user.id} sent text but not waiting for custom reason. Context: {context.user_data}")
        return ConversationHandler.END
    
    submission_id = context.user_data.get('moderation_rejecting_submission_id')
    logger.info(f"Processing custom rejection for submission {submission_id}")
    
    if not submission_id or submission_id not in moderation_data:
        logger.error(f"Submission {submission_id} not found in moderation_data")
        if update.message:
            await update.message.reply_text("❌ Error! Please start rejection again.")
        context.user_data.pop('moderation_rejecting_submission_id', None)
        context.user_data.pop('moderation_waiting_custom_reason', None)
        return ConversationHandler.END
    
    # Check if message has text
    if not update.message or not update.message.text:
        logger.error(f"Message has no text: {update.message}")
        if update.message:
            await update.message.reply_text("❌ Please send a text message!")
        return ConversationHandler.END
    
    custom_reason = update.message.text.strip()
    logger.info(f"Custom rejection reason: {custom_reason}")
    data = moderation_data[submission_id]
    
    # Send rejection to user
    try:
        logger.info(f"Sending rejection message to user {data['telegram_id']}")
        await context.bot.send_message(
            chat_id=data['telegram_id'],
            text=f"❌ <b>Sessions Rejected</b>\n\n{custom_reason}",
            parse_mode=ParseMode.HTML
        )
        logger.info(f"Rejection message sent successfully to user {data['telegram_id']}")
    except Exception as e:
        logger.error(f"Error sending rejection to user {data['telegram_id']}: {e}", exc_info=True)
    
    # Update submission status
    try:
        await db.update_submission_status(submission_id, 'rejected')
        logger.info(f"Submission {submission_id} status updated to 'rejected'")
    except Exception as e:
        logger.error(f"Error updating submission status: {e}", exc_info=True)
    
    # Update the message with custom reason prompt to show result
    result_message_id = data.get('result_message_id')
    result_chat_id = data.get('result_chat_id')
    
    # Send confirmation to admin
    await update.message.reply_text(
        f"✅ <b>Rejection sent</b>\n\n"
        f"Submission ID: {submission_id}\n"
        f"User: {data['username']}\n"
        f"Reason: {custom_reason}",
        parse_mode=ParseMode.HTML
    )
    
    # Try to remove buttons from the comparison result message
    if result_message_id and result_chat_id:
        try:
            await context.bot.edit_message_reply_markup(
                chat_id=result_chat_id,
                message_id=result_message_id,
                reply_markup=None
            )
            logger.info(f"Removed buttons from result message {result_message_id}")
        except Exception as e:
            logger.error(f"Error removing buttons from result message: {e}")
    
    # Clean up
    moderation_data.pop(submission_id, None)
    context.user_data.pop('moderation_rejecting_submission_id', None)
    context.user_data.pop('moderation_waiting_custom_reason', None)
    
    logger.info(f"Custom rejection processing completed for submission {submission_id}")
    
    return ConversationHandler.END

