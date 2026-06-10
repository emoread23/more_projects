"""Automatic payout system for accepted sessions"""

import asyncio
import random
import logging
from datetime import datetime, timedelta
from telegram.constants import ParseMode
from database import db
from config import SESSION_PRICE_BUY_MIN, SESSION_PRICE_BUY_MAX, PAYOUT_LOGS_CHAT_ID

logger = logging.getLogger(__name__)


def parse_processing_time(time_str: str) -> tuple:
    """
    Parse processing time string like "6.7-8.3 hours", "~2 hours", "5 minutes", or "1 minute"
    Returns: (min_hours, max_hours)
    """
    try:
        # Check if it's in minutes
        if "minutes" in time_str.lower() or "minute" in time_str.lower():
            if "-" in time_str:
                # "5-10 minutes" -> convert to hours
                parts = time_str.replace("minutes", "").replace("minute", "").strip().split("-")
                min_minutes = float(parts[0].strip())
                max_minutes = float(parts[1].strip())
                return (min_minutes / 60.0, max_minutes / 60.0)
            else:
                # "1 minute" or "5 minutes" -> convert to hours
                minutes = float(time_str.replace("minutes", "").replace("minute", "").strip())
                hours = minutes / 60.0
                return (hours, hours)
        
        # Check if it's in hours
        if "~" in time_str:
            # "~2 hours" -> (2, 2)
            hours = float(time_str.replace("~", "").replace("hours", "").replace("hour", "").strip())
            return (hours, hours)
        elif "-" in time_str:
            # "6.7-8.3 hours" -> (6.7, 8.3)
            parts = time_str.replace("hours", "").replace("hour", "").strip().split("-")
            return (float(parts[0].strip()), float(parts[1].strip()))
        else:
            # Fallback: try to extract number (assume hours)
            hours = float(time_str.replace("hours", "").replace("hour", "").strip())
            return (hours, hours)
    except Exception as e:
        logger.error(f"Error parsing processing time '{time_str}': {e}")
        return (2.0, 2.0)  # Default fallback


async def schedule_payout(context, submission_id: int, user_id: int, telegram_id: int, 
                         valid_sessions: int, processing_time_str: str):
    """
    Schedule automatic payout after processing time
    Returns: (payout_id, scheduled_at) or (None, None) if failed
    """
    try:
        # Parse processing time and get random time in range
        min_hours, max_hours = parse_processing_time(processing_time_str)
        random_hours = random.uniform(min_hours, max_hours)
        delay_seconds = int(random_hours * 3600)  # Convert to seconds
        
        # Calculate scheduled time
        scheduled_at = datetime.now() + timedelta(seconds=delay_seconds)
        
        # Calculate random price per session
        price_per_session = random.uniform(SESSION_PRICE_BUY_MIN, SESSION_PRICE_BUY_MAX)
        payout_amount = valid_sessions * price_per_session
        
        # Save to database
        payout_id = await db.create_scheduled_payout(
            submission_id, user_id, telegram_id, valid_sessions, 
            payout_amount, scheduled_at
        )
        
        if not payout_id:
            logger.error(f"Failed to create scheduled payout for submission {submission_id}")
            return None, None
        
        logger.info(f"Scheduled payout {payout_id} for user {telegram_id}: "
                   f"{valid_sessions} sessions, ${payout_amount:.2f}, in {random_hours:.1f} hours")
        
        # Schedule the task
        asyncio.create_task(process_payout_after_delay(
            context, payout_id, submission_id, user_id, telegram_id, 
            valid_sessions, payout_amount, delay_seconds
        ))
        
        return payout_id, scheduled_at
        
    except Exception as e:
        logger.error(f"Error scheduling payout: {e}", exc_info=True)
        return None, None


def format_time_remaining(scheduled_at) -> str:
    """Format remaining time until scheduled_at"""
    try:
        now = datetime.now()
        if isinstance(scheduled_at, str):
            try:
                scheduled = datetime.fromisoformat(scheduled_at.replace('Z', '+00:00'))
            except:
                scheduled = datetime.strptime(scheduled_at, '%Y-%m-%d %H:%M:%S')
        else:
            scheduled = scheduled_at
        
        if scheduled <= now:
            return "Processing..."
        
        delta = scheduled - now
        total_seconds = int(delta.total_seconds())
        
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        
        if hours > 0:
            return f"{hours}h {minutes}m"
        else:
            return f"{minutes}m"
    except Exception as e:
        logger.error(f"Error formatting time remaining: {e}")
        return "Calculating..."


async def process_payout_after_delay(context, payout_id: int, submission_id: int, 
                                     user_id: int, telegram_id: int, 
                                     valid_sessions: int, payout_amount: float, 
                                     delay_seconds: int):
    """
    Wait for delay and then process the payout
    """
    try:
        # Wait for the delay
        await asyncio.sleep(delay_seconds)
        
        # Process the payout
        await process_scheduled_payout(context, payout_id, submission_id, user_id, 
                                      telegram_id, valid_sessions, payout_amount)
    except asyncio.CancelledError:
        logger.warning(f"Payout {payout_id} was cancelled")
    except Exception as e:
        logger.error(f"Error in process_payout_after_delay for payout {payout_id}: {e}", exc_info=True)


async def process_scheduled_payout(context, payout_id: int, submission_id: int, 
                                  user_id: int, telegram_id: int, 
                                  valid_sessions: int, payout_amount: float):
    """
    Process a scheduled payout: update balance, stats, send notification
    """
    try:
        # Check if already processed
        payout_data = await db.get_payout_by_id(payout_id)
        
        if not payout_data or payout_data['processed'] == 1:
            logger.warning(f"Payout {payout_id} already processed or not found")
            return
        
        # Update user balance
        success = await db.update_user_balance(user_id, payout_amount, 'add')
        if not success:
            logger.error(f"Failed to update balance for user {user_id}")
            return
        
        # Update user statistics
        await db.update_user_stats(user_id, valid_sessions, 0, payout_amount)
        
        # Mark payout as processed
        await db.mark_payout_processed(payout_id)
        
        # Send notification to user
        try:
            await context.bot.send_message(
                chat_id=telegram_id,
                text=(
                    f"💰 <b>Balance Updated!</b>\n\n"
                    f"✅ <b>Valid sessions processed:</b> {valid_sessions}\n"
                    f"💵 <b>Amount added:</b> ${payout_amount:.2f}\n\n"
                    f"Your balance has been updated. Thank you!"
                ),
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            logger.error(f"Error sending payout notification to user {telegram_id}: {e}")
        
        # Log to payout logs chat (if configured)
        if PAYOUT_LOGS_CHAT_ID and PAYOUT_LOGS_CHAT_ID.strip():
            try:
                user = await db.get_user_by_telegram_id(telegram_id)
                username = user['username'] if user else f"user_{telegram_id}"
                
                chat_id = int(PAYOUT_LOGS_CHAT_ID) if PAYOUT_LOGS_CHAT_ID.strip().lstrip('-').isdigit() else PAYOUT_LOGS_CHAT_ID
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=(
                        f"💰 <b>Automatic Payout Processed</b>\n\n"
                        f"👤 <b>User:</b> {username}\n"
                        f"🆔 <b>User ID:</b> {user_id}\n"
                        f"📱 <b>Telegram ID:</b> {telegram_id}\n"
                        f"📦 <b>Submission ID:</b> {submission_id}\n"
                        f"✅ <b>Valid sessions:</b> {valid_sessions}\n"
                        f"💵 <b>Amount:</b> ${payout_amount:.2f}\n"
                        f"🕐 <b>Processed at:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                    ),
                    parse_mode=ParseMode.HTML
                )
            except Exception as e:
                logger.error(f"Error sending payout log: {e}")
        
        logger.info(f"Payout {payout_id} processed successfully: "
                   f"user {telegram_id}, ${payout_amount:.2f}")
        
    except Exception as e:
        logger.error(f"Error processing payout {payout_id}: {e}", exc_info=True)


async def restore_scheduled_payouts(context):
    """
    Restore and schedule all pending payouts from database on bot startup
    """
    try:
        pending_payouts = await db.get_pending_payouts()
        
        if not pending_payouts:
            logger.info("No pending payouts to restore")
            return
        
        logger.info(f"Restoring {len(pending_payouts)} pending payouts...")
        
        for payout in pending_payouts:
            # Parse scheduled_at (can be string or datetime)
            scheduled_at_str = payout['scheduled_at']
            if isinstance(scheduled_at_str, str):
                try:
                    # Try ISO format first
                    scheduled_at = datetime.fromisoformat(scheduled_at_str.replace('Z', '+00:00'))
                except:
                    # Fallback: try common SQLite datetime format
                    try:
                        scheduled_at = datetime.strptime(scheduled_at_str, '%Y-%m-%d %H:%M:%S')
                    except:
                        # Last resort: use current time
                        logger.warning(f"Could not parse scheduled_at '{scheduled_at_str}', using current time")
                        scheduled_at = datetime.now()
            else:
                scheduled_at = scheduled_at_str
            
            now = datetime.now()
            
            if scheduled_at <= now:
                # Should be processed immediately
                delay_seconds = 0
            else:
                # Calculate remaining delay
                delay_seconds = int((scheduled_at - now).total_seconds())
            
            # Schedule the payout
            asyncio.create_task(process_payout_after_delay(
                context, payout['payout_id'], payout['submission_id'], 
                payout['user_id'], payout['telegram_id'], 
                payout['valid_sessions'], payout['payout_amount'], 
                delay_seconds
            ))
            
            logger.info(f"Restored payout {payout['payout_id']} for user {payout['telegram_id']}, "
                       f"delay: {delay_seconds} seconds")
        
    except Exception as e:
        logger.error(f"Error restoring scheduled payouts: {e}", exc_info=True)

