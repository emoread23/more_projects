import aiosqlite
import hashlib
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from config import DATABASE_PATH


class Database:
    def __init__(self, db_path: str = DATABASE_PATH):
        self.db_path = db_path
    
    async def init_db(self):
        """Initialize database tables"""
        async with aiosqlite.connect(self.db_path) as db:
            # Users table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    invited_by TEXT,
                    balance REAL DEFAULT 0,
                    balance_on_withdrawal REAL DEFAULT 0,
                    total_sessions_submitted INTEGER DEFAULT 0,
                    valid_sessions INTEGER DEFAULT 0,
                    invalid_sessions INTEGER DEFAULT 0,
                    total_earned REAL DEFAULT 0,
                    status TEXT DEFAULT 'unverified',
                    referral_enabled INTEGER DEFAULT 0,
                    referral_min_sessions INTEGER DEFAULT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Add referral_min_sessions column if it doesn't exist (migration)
            try:
                await db.execute('ALTER TABLE users ADD COLUMN referral_min_sessions INTEGER DEFAULT NULL')
            except:
                pass  # Column already exists
            
            # Approved usernames (for invitations)
            await db.execute('''
                CREATE TABLE IF NOT EXISTS approved_usernames (
                    username TEXT PRIMARY KEY,
                    approved_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Session submissions
            await db.execute('''
                CREATE TABLE IF NOT EXISTS session_submissions (
                    submission_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    total_accounts INTEGER DEFAULT 0,
                    valid_accounts INTEGER DEFAULT 0,
                    invalid_accounts INTEGER DEFAULT 0,
                    payout_amount REAL DEFAULT 0,
                    check_time_seconds INTEGER DEFAULT 0,
                    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    checked_at TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            # Withdrawal requests
            await db.execute('''
                CREATE TABLE IF NOT EXISTS withdrawals (
                    withdrawal_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    amount REAL NOT NULL,
                    method TEXT NOT NULL,
                    network TEXT,
                    address TEXT NOT NULL,
                    memo TEXT,
                    status TEXT DEFAULT 'pending',
                    requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processed_at TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            # Saved withdrawal addresses
            await db.execute('''
                CREATE TABLE IF NOT EXISTS saved_addresses (
                    address_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    network TEXT NOT NULL,
                    address TEXT NOT NULL,
                    memo TEXT,
                    withdrawal_count INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id),
                    UNIQUE(user_id, network, address)
                )
            ''')
            
            # Settings table (for admin to change values)
            await db.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Bans table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS bans (
                    ban_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    telegram_id INTEGER,
                    ban_type TEXT NOT NULL,
                    reason TEXT,
                    banned_by INTEGER NOT NULL,
                    banned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP,
                    is_active INTEGER DEFAULT 1,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            # Freezes table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS freezes (
                    freeze_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    reason TEXT,
                    frozen_by INTEGER NOT NULL,
                    frozen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP,
                    is_permanent INTEGER DEFAULT 0,
                    is_active INTEGER DEFAULT 1,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            # Access codes table (temporary referral codes)
            await db.execute('''
                CREATE TABLE IF NOT EXISTS access_codes (
                    code_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    creator_telegram_id INTEGER NOT NULL,
                    validity_minutes INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL,
                    used INTEGER DEFAULT 0,
                    used_by_telegram_id INTEGER,
                    used_at TIMESTAMP
                )
            ''')
            
            # Scheduled payouts table (for automatic payouts after processing)
            await db.execute('''
                CREATE TABLE IF NOT EXISTS scheduled_payouts (
                    payout_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    submission_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    telegram_id INTEGER NOT NULL,
                    valid_sessions INTEGER NOT NULL,
                    payout_amount REAL NOT NULL,
                    scheduled_at TIMESTAMP NOT NULL,
                    processed INTEGER DEFAULT 0,
                    processed_at TIMESTAMP,
                    FOREIGN KEY (submission_id) REFERENCES session_submissions (submission_id),
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            # Daily limits table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS daily_limits (
                    limit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    date TEXT NOT NULL,
                    sessions_submitted INTEGER DEFAULT 0,
                    reset_time TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id),
                    UNIQUE(user_id, date)
                )
            ''')
            
            # Session details table (for statistics)
            await db.execute('''
                CREATE TABLE IF NOT EXISTS session_details (
                    detail_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    submission_id INTEGER NOT NULL,
                    session_token TEXT,
                    is_valid INTEGER DEFAULT 0,
                    payout_amount REAL DEFAULT 0,
                    manually_changed INTEGER DEFAULT 0,
                    change_details TEXT,
                    FOREIGN KEY (submission_id) REFERENCES session_submissions (submission_id)
                )
            ''')
            
            # Admin logs table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS admin_logs (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    admin_id INTEGER NOT NULL,
                    action_type TEXT NOT NULL,
                    target_user_id INTEGER,
                    details TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # User action logs table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS user_action_logs (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    action_type TEXT NOT NULL,
                    details TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            await db.commit()
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using SHA256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    # User methods
    async def create_user(self, username: str, password: str, telegram_id: int, invited_by: str) -> bool:
        """Create new user"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                password_hash = self.hash_password(password)
                await db.execute('''
                    INSERT INTO users (username, password_hash, telegram_id, invited_by)
                    VALUES (?, ?, ?, ?)
                ''', (username, password_hash, telegram_id, invited_by))
                await db.commit()
                return True
        except aiosqlite.IntegrityError:
            return False
    
    async def get_user_by_telegram_id(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        """Get user by Telegram ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('SELECT * FROM users WHERE telegram_id = ?', (telegram_id,)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None
    
    async def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user by username"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('SELECT * FROM users WHERE username = ?', (username,)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None
    
    async def verify_user_credentials(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Verify user login credentials"""
        password_hash = self.hash_password(password)
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT * FROM users WHERE username = ? AND password_hash = ?
            ''', (username, password_hash)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None
    
    async def update_user_password(self, user_id: int, new_password: str) -> bool:
        """Update user password"""
        try:
            password_hash = self.hash_password(new_password)
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    UPDATE users SET password_hash = ? WHERE user_id = ?
                ''', (password_hash, user_id))
                await db.commit()
                return True
        except Exception:
            return False
    
    async def clear_user_stats(self, user_id: int) -> bool:
        """Clear user statistics (for fake delete)"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    UPDATE users 
                    SET balance = 0,
                        balance_on_withdrawal = 0,
                        total_sessions_submitted = 0,
                        valid_sessions = 0,
                        invalid_sessions = 0,
                        total_earned = 0,
                        status = 'unverified',
                        referral_enabled = 0
                    WHERE user_id = ?
                ''', (user_id,))
                await db.commit()
                return True
        except Exception:
            return False
    
    async def update_user_balance(self, user_id: int, amount: float, operation: str = 'add') -> bool:
        """Update user balance"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                if operation == 'add':
                    await db.execute('''
                        UPDATE users SET balance = balance + ? WHERE user_id = ?
                    ''', (amount, user_id))
                elif operation == 'subtract':
                    await db.execute('''
                        UPDATE users SET balance = balance - ? WHERE user_id = ?
                    ''', (amount, user_id))
                await db.commit()
                return True
        except Exception:
            return False
    
    async def update_user_stats(self, user_id: int, valid: int, invalid: int, earned: float) -> bool:
        """Update user statistics after session check"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    UPDATE users 
                    SET total_sessions_submitted = total_sessions_submitted + ?,
                        valid_sessions = valid_sessions + ?,
                        invalid_sessions = invalid_sessions + ?,
                        total_earned = total_earned + ?
                    WHERE user_id = ?
                ''', (valid + invalid, valid, invalid, earned, user_id))
                
                # Check if user should be verified
                async with db.execute('''
                    SELECT valid_sessions FROM users WHERE user_id = ?
                ''', (user_id,)) as cursor:
                    row = await cursor.fetchone()
                    if row and row[0] >= 25:
                        await db.execute('''
                            UPDATE users SET status = 'verified' WHERE user_id = ?
                        ''', (user_id,))
                
                await db.commit()
                return True
        except Exception:
            return False
    
    # Approved usernames methods
    async def is_username_approved(self, username: str) -> bool:
        """Check if username is approved for invitations"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('''
                SELECT COUNT(*) FROM approved_usernames WHERE username = ?
            ''', (username,)) as cursor:
                row = await cursor.fetchone()
                return row[0] > 0 if row else False
    
    async def add_approved_username(self, username: str, approved_by: int) -> bool:
        """Add approved username"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    INSERT INTO approved_usernames (username, approved_by)
                    VALUES (?, ?)
                ''', (username, approved_by))
                await db.commit()
                return True
        except aiosqlite.IntegrityError:
            return False
    
    async def remove_approved_username(self, username: str) -> bool:
        """Remove approved username"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('DELETE FROM approved_usernames WHERE username = ?', (username,))
                await db.commit()
                return True
        except Exception:
            return False
    
    # Session submissions methods
    async def create_submission(self, user_id: int, filename: str, file_path: str) -> int:
        """Create new session submission"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('''
                INSERT INTO session_submissions (user_id, filename, file_path)
                VALUES (?, ?, ?)
            ''', (user_id, filename, file_path))
            await db.commit()
            return cursor.lastrowid
    
    async def update_submission_results(self, submission_id: int, total: int, valid: int, 
                                       invalid: int, payout: float, check_time: int) -> bool:
        """Update submission with check results"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    UPDATE session_submissions
                    SET status = 'checked',
                        total_accounts = ?,
                        valid_accounts = ?,
                        invalid_accounts = ?,
                        payout_amount = ?,
                        check_time_seconds = ?,
                        checked_at = CURRENT_TIMESTAMP
                    WHERE submission_id = ?
                ''', (total, valid, invalid, payout, check_time, submission_id))
                await db.commit()
                return True
        except Exception:
            return False
    
    async def update_submission_status(self, submission_id: int, status: str) -> bool:
        """Update submission status (accepted, rejected, etc)"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    UPDATE session_submissions
                    SET status = ?
                    WHERE submission_id = ?
                ''', (status, submission_id))
                await db.commit()
                return True
        except Exception:
            return False
    
    async def has_pending_submissions(self, user_id: int) -> bool:
        """Check if user has pending submissions (under moderation)"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                async with db.execute('''
                    SELECT COUNT(*) as count FROM session_submissions
                    WHERE user_id = ? AND status = 'pending'
                ''', (user_id,)) as cursor:
                    row = await cursor.fetchone()
                    return row[0] > 0 if row else False
        except Exception as e:
            logging.error(f"Error checking pending submissions: {e}")
            return False
    
    # Withdrawal methods
    async def create_withdrawal(self, user_id: int, amount: float, method: str, 
                               network: str, address: str, memo: str) -> int:
        """Create withdrawal request"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('''
                INSERT INTO withdrawals (user_id, amount, method, network, address, memo)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user_id, amount, method, network, address, memo))
            
            # Move money from balance to balance_on_withdrawal
            await db.execute('''
                UPDATE users 
                SET balance = balance - ?,
                    balance_on_withdrawal = balance_on_withdrawal + ?
                WHERE user_id = ?
            ''', (amount, amount, user_id))
            
            await db.commit()
            return cursor.lastrowid
    
    async def get_user_withdrawals(self, user_id: int) -> List[Dict[str, Any]]:
        """Get user withdrawal history"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT * FROM withdrawals 
                WHERE user_id = ? 
                ORDER BY requested_at DESC
            ''', (user_id,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
    
    # Saved addresses methods
    async def save_address(self, user_id: int, network: str, address: str, memo: str) -> bool:
        """Save withdrawal address"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    INSERT INTO saved_addresses (user_id, network, address, memo, withdrawal_count)
                    VALUES (?, ?, ?, ?, 1)
                    ON CONFLICT(user_id, network, address) 
                    DO UPDATE SET withdrawal_count = withdrawal_count + 1
                ''', (user_id, network, address, memo))
                await db.commit()
                return True
        except Exception:
            return False
    
    async def get_user_addresses(self, user_id: int, network: str) -> List[Dict[str, Any]]:
        """Get user saved addresses for specific network"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT * FROM saved_addresses 
                WHERE user_id = ? AND network = ?
                ORDER BY withdrawal_count DESC, created_at DESC
            ''', (user_id, network)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
    
    # Withdrawal management methods
    async def get_withdrawal_by_id(self, withdrawal_id: int) -> Optional[Dict[str, Any]]:
        """Get withdrawal by ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT w.*, u.telegram_id, u.username
                FROM withdrawals w
                JOIN users u ON w.user_id = u.user_id
                WHERE w.withdrawal_id = ?
            ''', (withdrawal_id,)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None
    
    async def update_withdrawal_status(self, withdrawal_id: int, status: str) -> bool:
        """Update withdrawal status"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    UPDATE withdrawals 
                    SET status = ?, processed_at = CURRENT_TIMESTAMP
                    WHERE withdrawal_id = ?
                ''', (status, withdrawal_id))
                await db.commit()
                return True
        except Exception:
            return False
    
    async def cancel_withdrawal(self, withdrawal_id: int) -> bool:
        """Cancel withdrawal and return money to balance"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Get withdrawal info
                db.row_factory = aiosqlite.Row
                async with db.execute('''
                    SELECT user_id, amount FROM withdrawals WHERE withdrawal_id = ?
                ''', (withdrawal_id,)) as cursor:
                    row = await cursor.fetchone()
                    if not row:
                        return False
                    
                    user_id = row['user_id']
                    amount = row['amount']
                
                # Return money from balance_on_withdrawal to balance
                await db.execute('''
                    UPDATE users 
                    SET balance = balance + ?,
                        balance_on_withdrawal = balance_on_withdrawal - ?
                    WHERE user_id = ?
                ''', (amount, amount, user_id))
                
                # Update withdrawal status
                await db.execute('''
                    UPDATE withdrawals 
                    SET status = 'cancelled', processed_at = CURRENT_TIMESTAMP
                    WHERE withdrawal_id = ?
                ''', (withdrawal_id,))
                
                await db.commit()
                return True
        except Exception as e:
            logging.error(f"Error cancelling withdrawal {withdrawal_id}: {e}")
            return False
    
    # Admin methods - User management
    async def get_all_users(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Get all users (for admin panel)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT * FROM users ORDER BY created_at DESC LIMIT ? OFFSET ?
            ''', (limit, offset)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
    
    async def update_user_field(self, user_id: int, field: str, value: Any) -> bool:
        """Update any user field (admin function)"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(f'UPDATE users SET {field} = ? WHERE user_id = ?', (value, user_id))
                await db.commit()
                logging.info(f"Updated user {user_id} field {field} to {value}")
                return True
        except Exception as e:
            logging.error(f"Error updating user {user_id} field {field}: {e}", exc_info=True)
            return False
    
    async def delete_user(self, user_id: int) -> bool:
        """Delete user (soft delete - clear all data)"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('DELETE FROM users WHERE user_id = ?', (user_id,))
                await db.commit()
                return True
        except Exception:
            return False
    
    # Ban methods
    async def ban_user(self, user_id: int, telegram_id: int, ban_type: str, 
                      reason: str, banned_by: int, expires_at: Optional[datetime] = None) -> bool:
        """Ban user"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    INSERT INTO bans (user_id, telegram_id, ban_type, reason, banned_by, expires_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (user_id, telegram_id, ban_type, reason, banned_by, expires_at))
                await db.commit()
                return True
        except Exception:
            return False
    
    async def unban_user(self, user_id: int) -> bool:
        """Unban user"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    UPDATE bans SET is_active = 0 WHERE user_id = ? AND is_active = 1
                ''', (user_id,))
                await db.commit()
                return True
        except Exception:
            return False
    
    async def is_user_banned(self, user_id: int = None, telegram_id: int = None) -> bool:
        """Check if user is banned"""
        async with aiosqlite.connect(self.db_path) as db:
            if user_id:
                async with db.execute('''
                    SELECT COUNT(*) FROM bans 
                    WHERE user_id = ? AND is_active = 1 
                    AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
                ''', (user_id,)) as cursor:
                    row = await cursor.fetchone()
                    return row[0] > 0 if row else False
            elif telegram_id:
                async with db.execute('''
                    SELECT COUNT(*) FROM bans 
                    WHERE telegram_id = ? AND is_active = 1 
                    AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
                ''', (telegram_id,)) as cursor:
                    row = await cursor.fetchone()
                    return row[0] > 0 if row else False
            return False
    
    # Freeze methods
    async def freeze_user(self, user_id: int, reason: str, frozen_by: int, 
                         is_permanent: bool = False, expires_at: Optional[datetime] = None) -> bool:
        """Freeze user account"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    INSERT INTO freezes (user_id, reason, frozen_by, is_permanent, expires_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (user_id, reason, frozen_by, 1 if is_permanent else 0, expires_at))
                await db.commit()
                return True
        except Exception:
            return False
    
    async def unfreeze_user(self, user_id: int) -> bool:
        """Unfreeze user account"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    UPDATE freezes SET is_active = 0 WHERE user_id = ? AND is_active = 1
                ''', (user_id,))
                await db.commit()
                return True
        except Exception:
            return False
    
    async def is_user_frozen(self, user_id: int) -> bool:
        """Check if user is frozen"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('''
                SELECT COUNT(*) FROM freezes 
                WHERE user_id = ? AND is_active = 1 
                AND (is_permanent = 1 OR expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
            ''', (user_id,)) as cursor:
                row = await cursor.fetchone()
                return row[0] > 0 if row else False
    
    # Daily limits methods
    async def get_daily_limit(self, user_id: int, date: str) -> Dict[str, Any]:
        """Get user's daily limit for specific date"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT * FROM daily_limits WHERE user_id = ? AND date = ?
            ''', (user_id, date)) as cursor:
                row = await cursor.fetchone()
                if row:
                    return dict(row)
                # Create new entry if doesn't exist
                await db.execute('''
                    INSERT INTO daily_limits (user_id, date, sessions_submitted)
                    VALUES (?, ?, 0)
                ''', (user_id, date))
                await db.commit()
                return {'user_id': user_id, 'date': date, 'sessions_submitted': 0}
    
    async def increment_daily_limit(self, user_id: int, date: str) -> bool:
        """Increment daily submission count"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    INSERT INTO daily_limits (user_id, date, sessions_submitted)
                    VALUES (?, ?, 1)
                    ON CONFLICT(user_id, date) 
                    DO UPDATE SET sessions_submitted = sessions_submitted + 1
                ''', (user_id, date))
                await db.commit()
                return True
        except Exception:
            return False
    
    # Session details methods
    async def add_session_detail(self, submission_id: int, session_token: str, 
                                 is_valid: bool, payout_amount: float,
                                 manually_changed: bool = False, change_details: str = None) -> int:
        """Add session detail for statistics"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('''
                INSERT INTO session_details 
                (submission_id, session_token, is_valid, payout_amount, manually_changed, change_details)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (submission_id, session_token, 1 if is_valid else 0, payout_amount, 
                  1 if manually_changed else 0, change_details))
            await db.commit()
            return cursor.lastrowid
    
    async def get_submission_details(self, submission_id: int) -> List[Dict[str, Any]]:
        """Get all session details for a submission"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT * FROM session_details WHERE submission_id = ?
            ''', (submission_id,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
    
    # Logging methods
    async def log_admin_action(self, admin_id: int, action_type: str, 
                              target_user_id: int = None, details: str = None) -> int:
        """Log admin action"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('''
                INSERT INTO admin_logs (admin_id, action_type, target_user_id, details)
                VALUES (?, ?, ?, ?)
            ''', (admin_id, action_type, target_user_id, details))
            await db.commit()
            return cursor.lastrowid
    
    async def log_user_action(self, user_id: int, action_type: str, details: str = None) -> int:
        """Log user action"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('''
                INSERT INTO user_action_logs (user_id, action_type, details)
                VALUES (?, ?, ?)
            ''', (user_id, action_type, details))
            await db.commit()
            return cursor.lastrowid
    
    # Withdrawal admin methods
    async def get_pending_withdrawals(self) -> List[Dict[str, Any]]:
        """Get all pending withdrawals"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT w.*, u.username, u.telegram_id, u.balance 
                FROM withdrawals w
                JOIN users u ON w.user_id = u.user_id
                WHERE w.status = 'pending'
                ORDER BY w.requested_at ASC
            ''') as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
    
    async def approve_withdrawal(self, withdrawal_id: int, receipt_link: str = None) -> bool:
        """Approve withdrawal"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Get withdrawal info
                db.row_factory = aiosqlite.Row
                async with db.execute('''
                    SELECT user_id, amount FROM withdrawals WHERE withdrawal_id = ?
                ''', (withdrawal_id,)) as cursor:
                    row = await cursor.fetchone()
                    if not row:
                        return False
                    user_id = row['user_id']
                    amount = row['amount']
                
                # Update withdrawal status
                await db.execute('''
                    UPDATE withdrawals 
                    SET status = 'completed', processed_at = CURRENT_TIMESTAMP
                    WHERE withdrawal_id = ?
                ''', (withdrawal_id,))
                
                # Move money from balance_on_withdrawal (it's already frozen)
                await db.execute('''
                    UPDATE users 
                    SET balance_on_withdrawal = balance_on_withdrawal - ?
                    WHERE user_id = ?
                ''', (amount, user_id))
                
                await db.commit()
                return True
        except Exception:
            return False
    
    async def reject_withdrawal(self, withdrawal_id: int, reason: str = None) -> bool:
        """Reject withdrawal and return money to balance"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Get withdrawal info
                db.row_factory = aiosqlite.Row
                async with db.execute('''
                    SELECT user_id, amount FROM withdrawals WHERE withdrawal_id = ?
                ''', (withdrawal_id,)) as cursor:
                    row = await cursor.fetchone()
                    if not row:
                        return False
                    user_id = row['user_id']
                    amount = row['amount']
                
                # Update withdrawal status
                await db.execute('''
                    UPDATE withdrawals 
                    SET status = 'rejected', processed_at = CURRENT_TIMESTAMP
                    WHERE withdrawal_id = ?
                ''', (withdrawal_id,))
                
                # Return money to balance
                await db.execute('''
                    UPDATE users 
                    SET balance = balance + ?,
                        balance_on_withdrawal = balance_on_withdrawal - ?
                    WHERE user_id = ?
                ''', (amount, amount, user_id))
                
                await db.commit()
                return True
        except Exception:
            return False

    async def get_setting(self, key: str, default: str = None) -> str:
        """Get a setting value from database"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                async with db.execute('SELECT value FROM settings WHERE key = ?', (key,)) as cursor:
                    row = await cursor.fetchone()
                    if row:
                        return row[0]
                    return default
        except Exception as e:
            logging.error(f"Error getting setting {key}: {e}")
            return default

    async def set_setting(self, key: str, value: str) -> bool:
        """Set a setting value in database"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    INSERT OR REPLACE INTO settings (key, value, updated_at)
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                ''', (key, value))
                await db.commit()
                return True
        except Exception as e:
            logging.error(f"Error setting setting {key}: {e}")
            return False
    
    async def create_access_code(self, code: str, creator_telegram_id: int, validity_minutes: int) -> bool:
        """Create a temporary access code"""
        try:
            from datetime import datetime, timedelta
            expires_at = datetime.now() + timedelta(minutes=validity_minutes)
            
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    INSERT INTO access_codes (code, creator_telegram_id, validity_minutes, expires_at)
                    VALUES (?, ?, ?, ?)
                ''', (code, creator_telegram_id, validity_minutes, expires_at))
                await db.commit()
                return True
        except Exception as e:
            logging.error(f"Error creating access code: {e}")
            return False
    
    async def get_access_code(self, code: str) -> Optional[Dict[str, Any]]:
        """Get access code info if valid and not used"""
        try:
            from datetime import datetime
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute('''
                    SELECT * FROM access_codes
                    WHERE code = ? AND used = 0 AND expires_at > ?
                ''', (code, datetime.now())) as cursor:
                    row = await cursor.fetchone()
                    if row:
                        return dict(row)
                    return None
        except Exception as e:
            logging.error(f"Error getting access code: {e}")
            return None
    
    async def use_access_code(self, code: str, user_telegram_id: int) -> bool:
        """Mark access code as used (atomic operation - only if not already used)"""
        try:
            from datetime import datetime
            async with aiosqlite.connect(self.db_path) as db:
                # Atomic operation: check if code is valid and not used, then mark as used
                async with db.execute('''
                    UPDATE access_codes
                    SET used = 1, used_by_telegram_id = ?, used_at = ?
                    WHERE code = ? AND used = 0 AND expires_at > ?
                ''', (user_telegram_id, datetime.now(), code, datetime.now())) as cursor:
                    rows_affected = cursor.rowcount
                    await db.commit()
                    return rows_affected > 0  # True if code was successfully marked as used
        except Exception as e:
            logging.error(f"Error using access code: {e}")
            return False
    
    async def check_access_code_used(self, code: str) -> bool:
        """Check if access code has been used"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                async with db.execute('''
                    SELECT used FROM access_codes WHERE code = ?
                ''', (code,)) as cursor:
                    row = await cursor.fetchone()
                    if row:
                        return row[0] == 1
                    return False  # Code doesn't exist
        except Exception as e:
            logging.error(f"Error checking access code: {e}")
            return False
    
    async def cleanup_expired_codes(self):
        """Remove expired access codes (optional cleanup)"""
        try:
            from datetime import datetime
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    DELETE FROM access_codes
                    WHERE expires_at < ? AND used = 0
                ''', (datetime.now(),))
                await db.commit()
        except Exception as e:
            logging.error(f"Error cleaning up expired codes: {e}")
    
    async def create_scheduled_payout(self, submission_id: int, user_id: int, telegram_id: int, 
                                     valid_sessions: int, payout_amount: float, scheduled_at) -> int:
        """Create a scheduled payout"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute('''
                    INSERT INTO scheduled_payouts 
                    (submission_id, user_id, telegram_id, valid_sessions, payout_amount, scheduled_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (submission_id, user_id, telegram_id, valid_sessions, payout_amount, scheduled_at))
                await db.commit()
                return cursor.lastrowid
        except Exception as e:
            logging.error(f"Error creating scheduled payout: {e}")
            return None
    
    async def get_pending_payouts(self):
        """Get all pending payouts that should be processed"""
        try:
            from datetime import datetime
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute('''
                    SELECT * FROM scheduled_payouts
                    WHERE processed = 0 AND scheduled_at <= ?
                    ORDER BY scheduled_at ASC
                ''', (datetime.now(),)) as cursor:
                    rows = await cursor.fetchall()
                    return [dict(row) for row in rows]
        except Exception as e:
            logging.error(f"Error getting pending payouts: {e}")
            return []
    
    async def get_payout_by_id(self, payout_id: int):
        """Get payout by ID"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute('''
                    SELECT * FROM scheduled_payouts WHERE payout_id = ?
                ''', (payout_id,)) as cursor:
                    row = await cursor.fetchone()
                    if row:
                        return dict(row)
                    return None
        except Exception as e:
            logging.error(f"Error getting payout by ID: {e}")
            return None
    
    async def mark_payout_processed(self, payout_id: int):
        """Mark payout as processed"""
        try:
            from datetime import datetime
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    UPDATE scheduled_payouts
                    SET processed = 1, processed_at = ?
                    WHERE payout_id = ?
                ''', (datetime.now(), payout_id))
                await db.commit()
                return True
        except Exception as e:
            logging.error(f"Error marking payout as processed: {e}")
            return False


# Global database instance
db = Database()

