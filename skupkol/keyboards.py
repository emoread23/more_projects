from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton


# Auth keyboards
def auth_keyboard():
    """Login/Register keyboard"""
    keyboard = [
        [InlineKeyboardButton("Login", callback_data="auth_login")],
        [InlineKeyboardButton("Register", callback_data="auth_register")]
    ]
    return InlineKeyboardMarkup(keyboard)


# Main menu keyboards
def main_menu_keyboard():
    """Main menu after registration"""
    keyboard = [
        [InlineKeyboardButton("📤 Submit Sessions", callback_data="menu_submit_sessions")],
        [InlineKeyboardButton("👤 Profile", callback_data="menu_profile"), 
         InlineKeyboardButton("📞 Contacts", callback_data="menu_contacts")],
        [InlineKeyboardButton("📖 FAQ & Rules", callback_data="menu_faq")],
        [InlineKeyboardButton("🔒 Privacy Policy", callback_data="menu_privacy")],
    ]
    return InlineKeyboardMarkup(keyboard)


def hide_credentials_keyboard():
    """Keyboard to hide credentials info"""
    keyboard = [
        [InlineKeyboardButton("Hide Information", callback_data="hide_credentials")]
    ]
    return InlineKeyboardMarkup(keyboard)


# Profile keyboards
def profile_keyboard(referral_enabled: bool = False):
    """Profile menu keyboard"""
    keyboard = [
        [InlineKeyboardButton("💸 Withdraw", callback_data="profile_withdraw")],
        [InlineKeyboardButton("📜 Withdrawal History", callback_data="profile_withdrawal_history")],
    ]
    
    if referral_enabled:
        keyboard.append([InlineKeyboardButton("🎁 Referral System", callback_data="profile_referral")])
    else:
        keyboard.append([InlineKeyboardButton("🔒 Referral System", callback_data="profile_referral_locked")])
    
    keyboard.extend([
        [InlineKeyboardButton("🗑️ Delete Data", callback_data="profile_delete_data")],
        [InlineKeyboardButton("🏠 Back to Menu", callback_data="back_to_main_menu")]
    ])
    
    return InlineKeyboardMarkup(keyboard)


# Withdrawal keyboards
def withdrawal_amount_keyboard():
    """Choose withdrawal amount"""
    keyboard = [
        [InlineKeyboardButton("100%", callback_data="withdraw_amount_100")],
        [InlineKeyboardButton("Custom Amount", callback_data="withdraw_amount_custom")],
        [InlineKeyboardButton("Back", callback_data="menu_profile")]
    ]
    return InlineKeyboardMarkup(keyboard)


def withdrawal_method_keyboard():
    """Choose withdrawal method"""
    keyboard = [
        [InlineKeyboardButton("@send", callback_data="withdraw_method_cryptobot")],
        [InlineKeyboardButton("Crypto", callback_data="withdraw_method_crypto")],
        [InlineKeyboardButton("Back", callback_data="menu_profile")]
    ]
    return InlineKeyboardMarkup(keyboard)


def network_selection_keyboard(saved_addresses: list = None):
    """Network selection for crypto withdrawal"""
    keyboard = []
    
    networks = ['TON', 'TRC', 'ETH', 'BEP20']
    
    if saved_addresses:
        # Show saved addresses with shortened display
        for addr in saved_addresses[:5]:  # Limit to 5 saved addresses
            network = addr['network']
            address = addr['address']
            short_addr = f"{address[:3]}...{address[-4:]}"
            keyboard.append([
                InlineKeyboardButton(
                    f"{network} {short_addr}",
                    callback_data=f"withdraw_saved_{addr['address_id']}"
                )
            ])
        keyboard.append([InlineKeyboardButton("➕ Add New Address", callback_data="withdraw_new_address")])
    else:
        # Show network selection
        for i in range(0, len(networks), 2):
            row = []
            for j in range(2):
                if i + j < len(networks):
                    network = networks[i + j]
                    row.append(InlineKeyboardButton(network, callback_data=f"withdraw_network_{network}"))
            keyboard.append(row)
    
    keyboard.append([InlineKeyboardButton("Back", callback_data="profile_withdraw")])
    
    return InlineKeyboardMarkup(keyboard)


def new_network_selection_keyboard():
    """Network selection for new address"""
    networks = ['TON', 'TRC', 'ETH', 'BEP20']
    keyboard = []
    
    for i in range(0, len(networks), 2):
        row = []
        for j in range(2):
            if i + j < len(networks):
                network = networks[i + j]
                row.append(InlineKeyboardButton(network, callback_data=f"withdraw_network_{network}"))
        keyboard.append(row)
    
    keyboard.append([InlineKeyboardButton("Back", callback_data="withdraw_method_crypto")])
    
    return InlineKeyboardMarkup(keyboard)


def confirm_withdrawal_keyboard():
    """Confirm withdrawal"""
    keyboard = [
        [InlineKeyboardButton("Confirm Withdrawal", callback_data="withdraw_confirm")],
        [InlineKeyboardButton("Back", callback_data="withdraw_method_crypto")],
        [InlineKeyboardButton("Cancel", callback_data="menu_profile")]
    ]
    return InlineKeyboardMarkup(keyboard)


def back_to_network_selection_keyboard():
    """Back to network selection"""
    keyboard = [
        [InlineKeyboardButton("Back to Network Selection", callback_data="withdraw_method_crypto")],
        [InlineKeyboardButton("Cancel", callback_data="menu_profile")]
    ]
    return InlineKeyboardMarkup(keyboard)


def change_address_keyboard():
    """Change address during memo input"""
    keyboard = [
        [InlineKeyboardButton("Change Address", callback_data="withdraw_change_address")],
        [InlineKeyboardButton("Cancel", callback_data="menu_profile")]
    ]
    return InlineKeyboardMarkup(keyboard)


# Session submission keyboards
def session_submission_keyboard():
    """After file is uploaded"""
    keyboard = [
        [InlineKeyboardButton("Submit for Review", callback_data="session_submit")],
        [InlineKeyboardButton("Change File", callback_data="session_change")],
        [InlineKeyboardButton("Back to Menu", callback_data="back_to_main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)


def back_to_menu_keyboard():
    """Simple back to menu button"""
    keyboard = [
        [InlineKeyboardButton("Back to Menu", callback_data="back_to_main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)


def contacts_keyboard(support_username: str, manager_username: str = None):
    """Contacts keyboard with link to support"""
    keyboard = [
        [InlineKeyboardButton("💬 Support", url=f"https://t.me/{support_username.replace('@', '')}")],
        [InlineKeyboardButton("🏠 Back to Menu", callback_data="back_to_main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)


def cancel_keyboard():
    """Cancel current operation"""
    keyboard = [
        [InlineKeyboardButton("Cancel", callback_data="back_to_main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)


# Referral code generation keyboards
def referral_code_time_keyboard():
    """Select code validity time"""
    keyboard = [
        [InlineKeyboardButton("5 minutes", callback_data="ref_code_time_5")],
        [InlineKeyboardButton("10 minutes", callback_data="ref_code_time_10")],
        [InlineKeyboardButton("15 minutes", callback_data="ref_code_time_15")],
        [InlineKeyboardButton("20 minutes", callback_data="ref_code_time_20")],
        [InlineKeyboardButton("30 minutes", callback_data="ref_code_time_30")],
        [InlineKeyboardButton("60 minutes", callback_data="ref_code_time_60")],
        [InlineKeyboardButton("✏️ Custom", callback_data="ref_code_time_custom")],
        [InlineKeyboardButton("♾️ Infinite", callback_data="ref_code_time_infinite")],
        [InlineKeyboardButton("🏠 Back to Profile", callback_data="menu_profile")]
    ]
    return InlineKeyboardMarkup(keyboard)


def back_to_profile_keyboard():
    """Back to profile button"""
    keyboard = [
        [InlineKeyboardButton("🏠 Back to Profile", callback_data="menu_profile")]
    ]
    return InlineKeyboardMarkup(keyboard)


def withdrawal_approval_keyboard(withdrawal_id: int):
    """Keyboard for approving/rejecting withdrawal requests"""
    keyboard = [
        [
            InlineKeyboardButton("✅ Принять", callback_data=f"withdrawal_approve_{withdrawal_id}"),
            InlineKeyboardButton("❌ Отклонить", callback_data=f"withdrawal_reject_{withdrawal_id}")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

