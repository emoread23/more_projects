"""Text messages for the bot"""

# Welcome and auth messages
WELCOME_TEXT = """
👋 Welcome to Session Collection Service!

To get started, you need:
1️⃣ Referral username from an existing user
2️⃣ Subscribe to our news channel

Let's begin!
"""

REFERRAL_PROMPT = """
📨 Please send the referral username you received:

Example: <code>admin</code>

This username must be approved in our system.
"""

REFERRAL_NOT_FOUND = """
❌ <b>Referral username not found!</b>

The username you entered is not approved in our database.

Please check with the person who invited you and try again.
"""

MUST_SUBSCRIBE = """
⚠️ <b>Subscription Required!</b>

To use this bot, you must subscribe to our news channel:
{channel}

After subscribing, send /start again.
"""

# Main menu
MAIN_MENU_TEXT = """
🏠 <b>Main Menu</b>

Welcome! Choose an option below:
"""

# Profile messages
PROFILE_TEXT = """
👤 <b>Profile Information</b>

💰 <b>Balance:</b> ${balance:.2f}{on_withdrawal}
📊 <b>Sessions Submitted:</b> {total_sessions}
✅ <b>Valid Sessions:</b> {valid_sessions}
❌ <b>Invalid Sessions:</b> {invalid_sessions}
💵 <b>Total Earned:</b> ${total_earned:.2f}
📦 <b>Submitted today:</b> {submitted_today} of {daily_limit}

━━━━━━━━━━━━━━━━
👤 <b>Username:</b> <code>{telegram_username}</code>
🆔 <b>User ID:</b> <code>{telegram_id}</code>
📋 <b>Status:</b> {status}
{status_progress}
"""

UNVERIFIED_STATUS_PROGRESS = """
Progress to Verified Seller: {valid}/{required} valid sessions
"""

VERIFIED_STATUS = "✅ Verified Seller"

# Session submission messages
SESSION_UPLOAD_PROMPT = """
📤 <b>Submit Sessions</b>

Please upload your session file.

<b>Accepted formats:</b>
• <code>.session</code>
• <code>.rar</code>
• <code>.zip</code>

<b>Maximum file size:</b> 100 MB

⏱ <b>Average check time per account:</b> ~35 minutes
💰 <b>Price per valid session:</b> $12.7 - $13.2
"""

SESSION_FILE_RECEIVED = """
✅ <b>File successfully received!</b>

📁 <b>Filename:</b> <code>{filename}</code>
📦 <b>Size:</b> {size}

Please choose an action:
"""

SESSION_INVALID_FORMAT = """
❌ Invalid file format!

Please upload a file in one of the following formats:
• .session
• .rar
• .zip

Returning to main menu...
"""

SESSION_SUBMITTED = """
✅ <b>File submitted for review!</b>

💰 <b>Price per valid session:</b> ${min_price:.2f} - ${max_price:.2f}
⏱ <b>Check time per account:</b> ~{time_per_account} minutes
📊 <b>Estimated total check time:</b> ~{total_time} minutes
📦 <b>Number of sessions found:</b> {session_count}

Your sessions are being processed. You will be notified when the check is complete.
"""

SESSION_CHECK_COMPLETE = """
✅ <b>Check Complete!</b>

⏱ <b>Check time:</b> {check_time}
📊 <b>Accounts processed:</b> {total_accounts}
✅ <b>Valid accounts:</b> {valid_accounts}
❌ <b>Invalid accounts:</b> {invalid_accounts}
💰 <b>Payout amount:</b> ${payout_amount:.2f}

💵 <b>Funds have been added to your balance!</b>

Thank you for your cooperation! 🎉
"""

# Withdrawal messages
WITHDRAWAL_SELECT_AMOUNT = """
💸 <b>Withdraw Funds</b>

💰 <b>Current balance:</b> ${balance:.2f}
💵 <b>Minimum withdrawal:</b> $10.00

Please select withdrawal amount:
"""

WITHDRAWAL_CUSTOM_AMOUNT = """
Enter the amount you want to withdraw:

Format: 1234.56

Minimum amount: $10.00
Maximum amount: ${balance:.2f}

Enter 0 to cancel.
"""

WITHDRAWAL_SELECT_METHOD = """
⚡ <b>Select Withdrawal Method</b>

💵 <b>Amount:</b> ${amount:.2f}

Please choose your preferred withdrawal method:
"""

WITHDRAWAL_SELECT_NETWORK = """
🌐 <b>Select Network</b>

💰 <b>Amount:</b> ${amount:.2f}

Please select the network for your withdrawal:
"""

WITHDRAWAL_ENTER_ADDRESS = """
📬 <b>Enter Withdrawal Address</b>

🌐 <b>Network:</b> {network}
💰 <b>Amount:</b> ${amount:.2f}

Please enter your <b>{network}</b> wallet address:
"""

WITHDRAWAL_ENTER_MEMO = """
📝 <b>Enter Memo (Optional)</b>

🌐 <b>Network:</b> {network}
💰 <b>Amount:</b> ${amount:.2f}
📬 <b>Address:</b> <code>{address}</code>

If a memo is required, please enter it.
Otherwise, enter <code>0</code> to skip.
"""

WITHDRAWAL_CONFIRM = """
✅ <b>Confirm Withdrawal</b>

💰 <b>Amount:</b> ${amount:.2f}
🌐 <b>Network:</b> {network}
📬 <b>Address:</b> <code>{address}</code>
{memo_text}
📊 <b>Withdrawals to this address:</b> {withdrawal_count}

Please confirm this withdrawal:
"""

WITHDRAWAL_SUCCESS = """
✅ <b>Withdrawal Request Sent</b>

Your withdrawal request has been successfully sent and will be processed within 16 hours.
"""

WITHDRAWAL_REJECTED = """
❌ <b>Withdrawal Request Rejected</b>

Your withdrawal request has been rejected. The funds have been returned to your balance.
"""

WITHDRAWAL_CRYPTO_COMPLETED = """
✅ <b>Withdrawal Completed</b>

Your funds have been sent to address <code>{address}</code>. Please wait for the transaction to be confirmed within 10 minutes.
"""

WITHDRAWAL_CRYPTOBOT_RECEIPT = """
✅ <b>Withdrawal Receipt</b>

Your withdrawal has been processed. Please find the receipt below:
"""

WITHDRAWAL_ENTER_CRYPTO_DETAILS = """
📝 <b>Send your details in the following format:</b>

<b>Address</b>
<b>USDT</b>
<b>Network</b>

Example:
<code>UQAbc123...xyz</code>
<code>USDT</code>
<code>TON</code>
"""

WITHDRAWAL_HISTORY = """
📜 <b>Withdrawal History</b>

{history}

<b>Total withdrawals:</b> {count}
"""

WITHDRAWAL_HISTORY_ITEM = """
━━━━━━━━━━━━━━━━
💰 <b>Amount:</b> ${amount:.2f}
🌐 <b>Network:</b> {network}
📬 <b>Address:</b> <code>{address}</code>
{memo}📅 <b>Date:</b> {date}
📊 <b>Status:</b> {status}
"""

NO_WITHDRAWAL_HISTORY = """
📜 <b>Withdrawal History</b>

You haven't made any withdrawals yet.
"""

# Password change messages
PASSWORD_CHANGE_OLD = """
🔐 <b>Change Password</b>

Please enter your current password:
"""

PASSWORD_CHANGE_NEW = """
Please enter your new password:
"""

PASSWORD_CHANGE_CONFIRM = """
Please confirm your new password:
"""

PASSWORD_CHANGE_SUCCESS = """
✅ <b>Password changed successfully!</b>

Your new password: <code>{password}</code>

Please save this information!
"""

PASSWORD_CHANGE_FAILED = """
❌ <b>Password change failed!</b>

<b>Reason:</b> {reason}

Please try again.
"""

# Error messages
ERROR_USERNAME_TAKEN = """
❌ This username is already taken!

Please choose a different username:
"""

ERROR_PASSWORDS_DONT_MATCH = """
❌ Passwords don't match!

Please enter your password again:
"""

ERROR_INVITER_NOT_FOUND = """
❌ Inviter username not found in database!

Registration cancelled. All entered data has been deleted.

Reason: Username not found in approved list.

Please contact support if you believe this is an error.
"""

ERROR_LOGIN_FAILED = """
❌ Login failed!

Incorrect username or password.

Please try again:
"""

ERROR_NO_BALANCE = """
❌ Нечего выводить!

У вас нет средств на балансе для вывода.
"""

ERROR_INSUFFICIENT_BALANCE = """
❌ Insufficient balance!

Your balance: ${balance:.2f}
Required: ${required:.2f}

Please enter a valid amount.
"""

ERROR_MINIMUM_WITHDRAWAL = """
❌ Amount below minimum!

Minimum withdrawal: ${minimum:.2f}
You entered: ${amount:.2f}

Please enter a valid amount.
"""

ERROR_INVALID_AMOUNT = """
❌ Invalid amount format!

Please enter amount in format: 1234.56

Try again:
"""

ERROR_INVALID_ADDRESS = """
❌ Invalid wallet address!

Please enter a valid address for {network} network.
"""

# Referral system
REFERRAL_LOCKED = """To unlock the referral system you need to submit at least {required} valid sessions.

{valid} of {required}"""

REFERRAL_UNLOCKED = """To unlock the referral system contact the owner."""

REFERRAL_INFO = """
🎁 <b>Referral System</b>

🔗 <b>Your referral link:</b>
<code>{link}</code>

Invite friends and earn bonuses!

<b>Statistics:</b>
👥 <b>Referrals:</b> {count}
💰 <b>Earned from referrals:</b> ${earned:.2f}
"""

# Contacts, FAQ, Privacy
CONTACTS_TEXT = """
📞 <b>Contacts</b>

Need help or have questions? Our team is here to assist you!

<b>💬 Support</b>
For technical issues, errors, or general questions, contact our support team.

Click the button below to contact us:
"""

FAQ_RULES_TEXT = """
📖 <b>FAQ & Rules</b>

━━━━━━━━━━━━━━━━
<b>📋 FREQUENTLY ASKED QUESTIONS</b>
━━━━━━━━━━━━━━━━

<b>❓ What files can I submit?</b>
✅ Accepted formats: <code>.session</code>, <code>.zip</code>, <code>.rar</code>
📦 Maximum file size: 100 MB

<b>❓ How does the verification process work?</b>
1️⃣ You upload your session file
2️⃣ Our system automatically verifies each session
3️⃣ Valid sessions are counted and added to your balance
4️⃣ You receive a detailed report with results

<b>❓ How long does verification take?</b>
⏱ <b>Standard processing:</b>
• 1-5 sessions: ~2 hours
• 6+ sessions: ~20-25 minutes per session
• Bulk submissions (5+): Faster processing

<b>❓ What happens to invalid sessions?</b>
❌ Invalid sessions are not compensated
📊 You'll receive a detailed breakdown of valid/invalid counts
📦 Invalid sessions archive is available upon request

<b>❓ How much do I earn per session?</b>
💰 Price range: $12.7 - $13.2 per valid session
📈 Prices may vary based on market conditions
💵 Exact payout is calculated after verification

<b>❓ When can I withdraw my earnings?</b>
💸 Minimum withdrawal: $10.00
⏱ Processing time: up to 16 hours
🌐 Supported networks: TON, TRC, ETH, BEP20
💳 Crypto Bot withdrawals also available

<b>❓ What is the referral system?</b>
🎁 Invite friends and earn bonuses
🔓 Unlock after submitting 300 valid sessions
📊 Track your referrals and earnings
💬 Contact owner for activation

<b>❓ What if my submission is rejected?</b>
📨 You'll receive a reason for rejection
🔄 You can submit again after rejection
❌ Common reasons: exceeded daily limit, invalid format

━━━━━━━━━━━━━━━━
<b>⚠️ IMPORTANT NOTES</b>
━━━━━━━━━━━━━━━━

• All submissions are subject to moderation
• Processing times are estimates and may vary
• Invalid sessions are permanently rejected
• Account violations may result in ban
• Terms and conditions may change

━━━━━━━━━━━━━━━━
<b>🚫 PROHIBITED</b>
━━━━━━━━━━━━━━━━

• Using additional accounts
• Reselling
• Attempts to deceive administration
• Insulting administration
• Spam/flood in private messages to administration
• Deliberate upload of low-quality sessions (more than 60% of limit)

━━━━━━━━━━━━━━━━
<b>ℹ️ ADDITIONALLY</b>
━━━━━━━━━━━━━━━━

• If you encounter errors, contact support or owner
• Exchange restrictions/commissions may apply
• We pay $5 for finding serious bugs

<b>📞 Need Help?</b>
Contact Support: @{support_username}

Thank you for following our rules! 🙏
"""

PRIVACY_POLICY_TEXT = """
🔒 <b>Privacy Policy</b>

This Privacy Policy describes how we collect, use, and protect your information when using our Telegram bot service.

━━━━━━━━━━━━━━━━
<b>📊 INFORMATION WE COLLECT</b>
━━━━━━━━━━━━━━━━

<b>Personal Data:</b>
• Telegram User ID and Username
• Registration information
• Referral data

<b>Session Data:</b>
• Submitted session files (.session, .zip, .rar)
• File metadata and verification results
• Processing timestamps

<b>Financial Data:</b>
• Account balance and transaction history
• Withdrawal requests and addresses
• Payment records

<b>Usage Data:</b>
• Bot interaction logs
• Command usage statistics
• Support conversations

━━━━━━━━━━━━━━━━
<b>🔧 HOW WE USE YOUR DATA</b>
━━━━━━━━━━━━━━━━

✅ Process and verify your session submissions
✅ Manage your account and balance
✅ Process withdrawal requests
✅ Provide customer support
✅ Improve service functionality
✅ Ensure security and prevent fraud

━━━━━━━━━━━━━━━━
<b>🔐 DATA SECURITY</b>
━━━━━━━━━━━━━━━━

🔒 All data is encrypted and stored on secure servers
🛡️ Regular security audits and updates
🚫 No unauthorized access to your data

━━━━━━━━━━━━━━━━
<b>📤 DATA SHARING</b>
━━━━━━━━━━━━━━━━

<b>We DO NOT share:</b>
❌ Your session files with third parties
❌ Your personal information for marketing
❌ Your financial data without consent

<b>Limited sharing only:</b>
✅ With service providers (hosting, payments)
✅ When required by law
✅ To prevent fraud
✅ With your explicit consent

━━━━━━━━━━━━━━━━
<b>📞 CONTACT</b>
━━━━━━━━━━━━━━━━

<b>Privacy Questions:</b>
📞 Support: @{support_username}

━━━━━━━━━━━━━━━━

<b>⚠️ Important:</b>
• Service is not intended for users under 18
• We may update this policy periodically
• Continued use implies acceptance
• Your data may be processed outside your country

<b>🔐 Your privacy is important to us.</b>
We are committed to protecting your personal information.

Thank you for trusting us! 🙏
"""

