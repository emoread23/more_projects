import os
from dotenv import load_dotenv

load_dotenv()

# Bot settings
BOT_TOKEN = os.getenv('BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE')
# Parse ADMIN_IDS, removing whitespace from each ID
ADMIN_IDS = [int(id.strip()) for id in os.getenv('ADMIN_IDS', '').split(',') if id.strip()]
LOGS_CHAT_ID = os.getenv('LOGS_CHAT_ID', '')
SUBMISSIONS_CHAT_ID = os.getenv('SUBMISSIONS_CHAT_ID', '')  # Чат для обработки сессий
WITHDRAWALS_CHAT_ID = os.getenv('WITHDRAWALS_CHAT_ID', '')  # Чат для выплат
MODERATION_CHAT_ID = int(os.getenv('MODERATION_CHAT_ID', '-4994539203'))  # Чат для модерации сессий
PAYOUT_LOGS_CHAT_ID = os.getenv('PAYOUT_LOGS_CHAT_ID', '')  # Чат для логов автоматических зачислений
GENERAL_LOGS_CHAT_ID = os.getenv('GENERAL_LOGS_CHAT_ID', '')  # Чат для общих логов (без кнопок)
REFERRAL_LOGS_CHAT_ID = os.getenv('REFERRAL_LOGS_CHAT_ID', '')  # Чат для логов входов/рефералов

# Referral code access IDs (users who can generate temporary access codes)
REFERRAL_CODE_ACCESS_IDS = [int(id.strip()) for id in os.getenv('REFERRAL_CODE_ACCESS_IDS', '201039354,278247293').split(',') if id.strip()]

# News channel for subscription check
NEWS_CHANNEL_ID = -1003277904951  # @hahahahaskuup
NEWS_CHANNEL_USERNAME = "@hahahahaskuup"

# Contact usernames
SUPPORT_USERNAME = 'MasterSessionSupport'
MANAGER_USERNAME = 'MasterSessionSupport'  # Kept for backward compatibility, but uses same support username

# Database settings
DATABASE_PATH = 'database.db'

# File upload settings
MAX_FILE_SIZE_MB = 100
ALLOWED_EXTENSIONS = ['.session', '.rar', '.zip']
UPLOAD_FOLDER = 'uploads'
TEMP_FOLDER = 'temp'

# Session checking settings
MIN_VALID_SESSIONS_FOR_VERIFIED = 25
MIN_VALID_SESSIONS_FOR_REFERRAL = 300

# Withdrawal settings
MIN_WITHDRAWAL_AMOUNT = 10.0
WITHDRAWAL_TIME_HOURS = 16
SUPPORTED_NETWORKS = ['TON', 'TRC', 'ETH', 'BEP20']

# Session prices (can be changed via admin panel)
SESSION_PRICE_MIN = 11.50  # Продажа в шопе
SESSION_PRICE_BUY_MIN = 12.7  # Покупка от
SESSION_PRICE_BUY_MAX = 13.2  # Покупка до

# Check time per account (minutes)
# Original values (saved for restoration)
_ORIGINAL_CHECK_TIME_PER_ACCOUNT_MIN = 20.0  # For 6 sessions: 120/6 = 20 min per session
_ORIGINAL_CHECK_TIME_PER_ACCOUNT_MAX = 25.0  # For 6 sessions: 150/6 = 25 min per session
_ORIGINAL_CHECK_TIME_PER_ACCOUNT_BULK_MIN = 20.0
_ORIGINAL_CHECK_TIME_PER_ACCOUNT_BULK_MAX = 25.0

# Current values
# Note: For sessions <= 6, fixed time 2-2.5 hours is used (see calculate_processing_time)
CHECK_TIME_PER_ACCOUNT_MIN = 20.0  # Used for calculation reference (not directly for <= 6 sessions)
CHECK_TIME_PER_ACCOUNT_MAX = 25.0  # Used for calculation reference (not directly for <= 6 sessions)
CHECK_TIME_PER_ACCOUNT_BULK_MIN = 20.0  # При объеме от 7 аккаунтов - минимум
CHECK_TIME_PER_ACCOUNT_BULK_MAX = 25.0  # При объеме от 7 аккаунтов - максимум
BULK_THRESHOLD = 7  # Порог для bulk обработки (changed from 5 to 7, since <=6 uses fixed time)

def restore_original_check_times():
    """Restore original check time values"""
    global CHECK_TIME_PER_ACCOUNT_MIN, CHECK_TIME_PER_ACCOUNT_MAX
    global CHECK_TIME_PER_ACCOUNT_BULK_MIN, CHECK_TIME_PER_ACCOUNT_BULK_MAX
    CHECK_TIME_PER_ACCOUNT_MIN = _ORIGINAL_CHECK_TIME_PER_ACCOUNT_MIN
    CHECK_TIME_PER_ACCOUNT_MAX = _ORIGINAL_CHECK_TIME_PER_ACCOUNT_MAX
    CHECK_TIME_PER_ACCOUNT_BULK_MIN = _ORIGINAL_CHECK_TIME_PER_ACCOUNT_BULK_MIN
    CHECK_TIME_PER_ACCOUNT_BULK_MAX = _ORIGINAL_CHECK_TIME_PER_ACCOUNT_BULK_MAX

def set_fast_check_times():
    """Set check times to 1 minute"""
    global CHECK_TIME_PER_ACCOUNT_MIN, CHECK_TIME_PER_ACCOUNT_MAX
    global CHECK_TIME_PER_ACCOUNT_BULK_MIN, CHECK_TIME_PER_ACCOUNT_BULK_MAX
    CHECK_TIME_PER_ACCOUNT_MIN = 1.0
    CHECK_TIME_PER_ACCOUNT_MAX = 1.0
    CHECK_TIME_PER_ACCOUNT_BULK_MIN = 1.0
    CHECK_TIME_PER_ACCOUNT_BULK_MAX = 1.0

# Daily limit for session submissions
DAILY_SESSION_LIMIT = 25
RESET_TIME_MSC = 21  # 21:00 МСК для обновления счетчика
RESET_TIMEZONE_OFFSET = -3  # Смещение для США/ЕС (00:00 по их времени)

# Create necessary folders
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(TEMP_FOLDER, exist_ok=True)

