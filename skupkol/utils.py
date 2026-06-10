"""Utility functions for the bot"""

import os
import logging
from datetime import datetime
from typing import Optional
from config import LOGS_CHAT_ID

logger = logging.getLogger(__name__)


def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"


def format_duration(seconds: int) -> str:
    """Format duration in human-readable format"""
    if seconds < 60:
        return f"{seconds} seconds"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes} minute{'s' if minutes != 1 else ''}"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        if minutes > 0:
            return f"{hours} hour{'s' if hours != 1 else ''} {minutes} minute{'s' if minutes != 1 else ''}"
        return f"{hours} hour{'s' if hours != 1 else ''}"


async def log_to_admin(context, message: str, level: str = "INFO"):
    """Send log message to admin chat"""
    if not LOGS_CHAT_ID:
        return
    
    emoji = {
        "INFO": "ℹ️",
        "WARNING": "⚠️",
        "ERROR": "❌",
        "SUCCESS": "✅"
    }
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_message = f"{emoji.get(level, 'ℹ️')} <b>{level}</b>\n"
    log_message += f"🕐 {timestamp}\n\n"
    log_message += message
    
    try:
        await context.bot.send_message(
            chat_id=LOGS_CHAT_ID,
            text=log_message,
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Failed to send log to admin: {e}")


def validate_crypto_address(address: str, network: str) -> bool:
    """
    Validate cryptocurrency address format
    (Basic validation - implement proper validation for production)
    """
    if not address or len(address) < 10:
        return False
    
    # Basic validation by network
    validations = {
        'TON': lambda a: len(a) >= 48,
        'TRC': lambda a: a.startswith('T') and len(a) == 34,
        'ETH': lambda a: a.startswith('0x') and len(a) == 42,
        'BEP20': lambda a: a.startswith('0x') and len(a) == 42,
    }
    
    validator = validations.get(network)
    if validator:
        return validator(address)
    
    return True  # Allow by default if network not recognized


def extract_session_count(file_path: str) -> int:
    """
    Extract session count from uploaded file (zip, rar, or session file)
    """
    import zipfile
    import os
    
    file_ext = os.path.splitext(file_path)[1].lower()
    
    if file_ext == '.session':
        # Single session file
        return 1
    elif file_ext == '.zip':
        try:
            with zipfile.ZipFile(file_path, 'r') as zip_ref:
                # Count .session files in archive
                session_count = sum(1 for name in zip_ref.namelist() 
                                   if name.lower().endswith('.session'))
                return session_count if session_count > 0 else 1
        except Exception as e:
            logger.error(f"Error extracting from zip: {e}")
            return 1
    elif file_ext == '.rar':
        try:
            import rarfile
            with rarfile.RarFile(file_path, 'r') as rar_ref:
                # Count .session files in archive
                session_count = sum(1 for name in rar_ref.namelist() 
                                   if name.lower().endswith('.session'))
                return session_count if session_count > 0 else 1
        except ImportError:
            logger.warning("rarfile not installed, cannot extract from RAR")
            return 1
        except Exception as e:
            logger.error(f"Error extracting from rar: {e}")
            return 1
    else:
        return 1


def clean_old_files(directory: str, days: int = 30):
    """Clean files older than specified days"""
    import time
    
    if not os.path.exists(directory):
        return
    
    current_time = time.time()
    cutoff_time = current_time - (days * 86400)  # days to seconds
    
    for root, dirs, files in os.walk(directory):
        for file in files:
            file_path = os.path.join(root, file)
            try:
                file_time = os.path.getmtime(file_path)
                if file_time < cutoff_time:
                    os.remove(file_path)
                    logger.info(f"Deleted old file: {file_path}")
            except Exception as e:
                logger.error(f"Error deleting file {file_path}: {e}")


def safe_username(username: str) -> str:
    """Sanitize username for safe storage"""
    # Remove special characters, keep only alphanumeric and underscore
    import re
    return re.sub(r'[^\w]', '', username)[:32]


def generate_transaction_id() -> str:
    """Generate unique transaction ID"""
    import uuid
    return str(uuid.uuid4())[:8].upper()


class RateLimiter:
    """Simple rate limiter for user actions"""
    
    def __init__(self):
        self.user_actions = {}
    
    def check_rate_limit(self, user_id: int, action: str, 
                        max_per_minute: int = 5) -> bool:
        """
        Check if user exceeded rate limit for specific action
        Returns True if allowed, False if rate limited
        """
        import time
        
        current_time = time.time()
        key = f"{user_id}:{action}"
        
        if key not in self.user_actions:
            self.user_actions[key] = []
        
        # Clean old entries (older than 1 minute)
        self.user_actions[key] = [
            timestamp for timestamp in self.user_actions[key]
            if current_time - timestamp < 60
        ]
        
        # Check if limit exceeded
        if len(self.user_actions[key]) >= max_per_minute:
            return False
        
        # Add current action
        self.user_actions[key].append(current_time)
        return True


# Global rate limiter instance
rate_limiter = RateLimiter()

