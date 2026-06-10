# Telegram Session Collection Bot

A professional Telegram bot for collecting and managing Telegram session files with integrated payment system.

## Features

### User Features
- 🔐 **Secure Registration & Login System**
  - Username/password authentication
  - Invitation-based registration
  - Password change functionality
  
- 📤 **Session File Upload**
  - Support for .session, .rar, .zip files
  - Automatic validation
  - File size limit: 100 MB
  
- 👤 **User Profile**
  - Balance tracking
  - Session statistics (valid/invalid)
  - User status system (Unverified → Verified Seller)
  - Total earnings display
  
- 💰 **Withdrawal System**
  - Multiple crypto networks (TON, TRC, ETH, BEP20)
  - Saved address management
  - Withdrawal history
  - Minimum withdrawal: $10
  
- 🎁 **Referral System** (unlocked after 250 valid sessions)
  - Invite friends and earn bonuses
  - Track referral earnings
  
### Admin Features (Coming Soon)
- User management
- Session verification
- Withdrawal processing
- Approved usernames management
- Broadcast messages
- Statistics dashboard

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd skupkol
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create `.env` file:
```bash
cp .env.example .env
```

4. Edit `.env` and add your configuration:
```env
BOT_TOKEN=your_bot_token_here
ADMIN_IDS=123456789,987654321
LOGS_CHAT_ID=-1001234567890
```

5. Run the bot:
```bash
python bot.py
```

## Project Structure

```
skupkol/
├── bot.py                 # Main bot file
├── config.py             # Configuration settings
├── database.py           # Database models and queries
├── keyboards.py          # Telegram keyboards
├── texts.py              # Bot messages
├── requirements.txt      # Python dependencies
├── .env                  # Environment variables (create this)
├── handlers/             # Bot handlers
│   ├── __init__.py
│   ├── auth.py          # Authentication handlers
│   ├── menu.py          # Menu navigation
│   ├── sessions.py      # Session upload handlers
│   ├── profile.py       # Profile management
│   ├── withdrawal.py    # Withdrawal system
│   └── withdrawal_history.py
├── uploads/             # Uploaded files (auto-created)
└── temp/                # Temporary files (auto-created)
```

## Database Schema

The bot uses SQLite database with the following tables:
- `users` - User accounts
- `approved_usernames` - Whitelisted inviter usernames
- `session_submissions` - Uploaded session files
- `withdrawals` - Withdrawal requests
- `saved_addresses` - User's saved crypto addresses
- `settings` - Dynamic bot settings

## Configuration

### Config Variables (config.py)
- `MAX_FILE_SIZE_MB` - Maximum upload file size (default: 100 MB)
- `MIN_WITHDRAWAL_AMOUNT` - Minimum withdrawal (default: $10)
- `MIN_VALID_SESSIONS_FOR_VERIFIED` - Sessions needed for verified status (default: 25)
- `MIN_VALID_SESSIONS_FOR_REFERRAL` - Sessions needed for referral system (default: 250)
- `WITHDRAWAL_TIME_HOURS` - Processing time for withdrawals (default: 16 hours)

## Usage

### First Time Setup
1. Start the bot with `/start`
2. Add approved usernames to database (admin panel required)
3. Users can register using approved inviter usernames

### User Workflow
1. Register/Login
2. Upload session files
3. Wait for verification
4. Check balance in profile
5. Request withdrawal when minimum reached

### Admin Workflow (Coming Soon)
1. Approve usernames for registration
2. Review uploaded sessions
3. Mark sessions as valid/invalid
4. Process withdrawal requests
5. Send broadcasts to users

## Security Notes

⚠️ **Important Security Considerations:**
- Store `.env` file securely and never commit it
- Use strong passwords for user accounts
- Regularly backup the database
- Monitor suspicious activities
- Keep the bot token secret

## Support

For support and questions, contact the administrator through the bot's support section.

## License

This project is private and proprietary. Unauthorized copying or distribution is prohibited.

## TODO

- [ ] Admin panel implementation
- [ ] Automated session checking system
- [ ] CryptoBot payment integration
- [ ] Ticket support system
- [ ] Advanced referral system
- [ ] Multi-language support
- [ ] Enhanced security features
- [ ] Statistics and analytics

## Changelog

### Version 1.0.0 (Initial Release)
- Basic authentication system
- Session upload functionality
- Profile management
- Withdrawal system (crypto)
- Referral system framework
- Database structure

