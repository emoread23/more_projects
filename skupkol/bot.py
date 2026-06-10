"""Main bot file"""

import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters
)

from config import BOT_TOKEN
from database import db

# Import handlers
from handlers.auth import (
    start, handle_referral, cancel_auth, delete_referral_code,
    WAITING_REFERRAL
)
from handlers.menu import show_main_menu, menu_handler
from handlers.sessions import (
    start_session_upload, handle_file_upload, submit_session_file,
    change_session_file, cancel_session_upload,
    UPLOAD_FILE, FILE_UPLOADED
)
from handlers.profile import (
    show_profile, referral_system, generate_access_code, handle_custom_code_time,
    start_password_change, password_old_input, password_new_input, password_confirm_input,
    switch_account, cancel_password_change,
    PASSWORD_OLD, PASSWORD_NEW, PASSWORD_CONFIRM, CUSTOM_CODE_TIME
)
from handlers.withdrawal import (
    handle_withdrawal_approve, handle_withdrawal_reject, handle_cryptobot_receipt,
    start_withdrawal, select_withdrawal_amount, custom_amount_input,
    select_withdrawal_method, select_network, enter_address, enter_memo,
    confirm_withdrawal, cancel_withdrawal, enter_crypto_details,
    SELECT_AMOUNT, CUSTOM_AMOUNT_INPUT, SELECT_METHOD, SELECT_NETWORK,
    ENTER_ADDRESS, ENTER_MEMO, ENTER_CRYPTO_DETAILS
)
from handlers.withdrawal_history import show_withdrawal_history
from handlers.delete_data import confirm_delete_first, confirm_delete_second, delete_data_final
from handlers.admin import (
    admin_panel, admin_users_menu, admin_find_user, handle_find_user, show_user_actions,
    admin_edit_user, admin_set_field, handle_field_value, admin_ban_user, admin_set_ban_type,
    handle_ban_reason, admin_unban_user, admin_freeze_user, admin_set_freeze_type,
    handle_freeze_reason, admin_unfreeze_user, admin_delete_user, admin_delete_confirm,
    admin_find_user_back, admin_stats, admin_settings, admin_settings_select_target,
    admin_settings_enter_username, admin_settings_list, admin_setting_select, admin_setting_save,
    ADMIN_MAIN, ADMIN_SELECT_USER, ADMIN_EDIT_USER, ADMIN_BAN_USER, ADMIN_FREEZE_USER,
    ADMIN_EDIT_FIELD, ADMIN_SET_BAN_REASON, ADMIN_SET_FREEZE_REASON,
    ADMIN_SETTINGS_MAIN, ADMIN_SETTINGS_EDIT, ADMIN_SETTINGS_SELECT_TARGET, ADMIN_SETTINGS_ENTER_USERNAME
)
from handlers.admin_broadcasts import (
    admin_broadcasts_menu, auto_broadcasts_menu, create_broadcast, broadcast_select_target,
    broadcast_enter_username, autobc_add_handler,
    autobc_set_interval, autobc_set_text, autobc_view_handler, autobc_toggle_handler,
    autobc_delete_handler, autobc_edit_handler, autobc_edit_text, autobc_cancel_handler,
    broadcast_start_handler, broadcast_stop_handler, process_broadcast,
    WAITING_BROADCAST, WAITING_AUTO_BC_INTERVAL, WAITING_AUTO_BC_TEXT, WAITING_AUTO_BC_EDIT_TEXT,
    WAITING_BROADCAST_TARGET, WAITING_BROADCAST_USERNAME
)
from handlers.moderation import (
    moderation_auto_verify, handle_comparison_file, moderation_accept,
    moderation_reject, moderation_reject_reason, handle_custom_rejection_reason,
    refresh_time_remaining,
    WAITING_FOR_COMPARISON_FILE
)

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Suppress PTBUserWarning about per_message=False (not critical)
logging.getLogger('telegram.ext').setLevel(logging.ERROR)


async def post_init(application: Application):
    """Initialize database after bot starts"""
    # Delete webhook if exists (to avoid conflict with polling)
    try:
        await application.bot.delete_webhook(drop_pending_updates=True)
        logger.info("Webhook deleted successfully")
    except Exception as e:
        logger.warning(f"Error deleting webhook (may not exist): {e}")
    
    await db.init_db()
    logger.info("Database initialized")
    
    # Initialize broadcasts system
    from handlers.admin_broadcasts import init_broadcasts
    await init_broadcasts(application)
    
    # Restore scheduled payouts
    from handlers.auto_payout import restore_scheduled_payouts
    await restore_scheduled_payouts(application)
    
    logger.info("Bot started successfully!")


def main():
    """Start the bot"""
    # Create application
    application = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    
    # Auth conversation handler (simplified)
    auth_conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            WAITING_REFERRAL: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_referral)],
        },
        fallbacks=[CommandHandler('cancel', cancel_auth)],
        name="auth_conversation",
        persistent=False
    )
    
    # Session upload conversation handler
    session_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_session_upload, pattern='^menu_submit_sessions$')],
        states={
            UPLOAD_FILE: [
                MessageHandler(filters.Document.ALL, handle_file_upload),
                CallbackQueryHandler(submit_session_file, pattern='^session_submit$'),  # Also handle in UPLOAD_FILE
                CallbackQueryHandler(change_session_file, pattern='^session_change$'),
                CallbackQueryHandler(show_main_menu, pattern='^back_to_main_menu$')
            ],
            FILE_UPLOADED: [
                CallbackQueryHandler(submit_session_file, pattern='^session_submit$'),
                CallbackQueryHandler(change_session_file, pattern='^session_change$'),
                CallbackQueryHandler(show_main_menu, pattern='^back_to_main_menu$'),
                MessageHandler(filters.Document.ALL, handle_file_upload)  # Allow re-upload
            ],
        },
        fallbacks=[
            CommandHandler('cancel', cancel_session_upload),
            CallbackQueryHandler(show_main_menu, pattern='^back_to_main_menu$')
        ],
        name="session_conversation",
        persistent=False
    )
    
    # Password change conversation handler
    password_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_password_change, pattern='^profile_change_password$')],
        states={
            PASSWORD_OLD: [MessageHandler(filters.TEXT & ~filters.COMMAND, password_old_input)],
            PASSWORD_NEW: [MessageHandler(filters.TEXT & ~filters.COMMAND, password_new_input)],
            PASSWORD_CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, password_confirm_input)],
        },
        fallbacks=[
            CommandHandler('cancel', cancel_password_change),
            CallbackQueryHandler(show_main_menu, pattern='^back_to_main_menu$')
        ],
        name="password_conversation",
        persistent=False
    )
    
    # Withdrawal conversation handler
    withdrawal_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_withdrawal, pattern='^profile_withdraw$')],
        states={
            SELECT_AMOUNT: [
                CallbackQueryHandler(select_withdrawal_amount, pattern='^withdraw_amount_')
            ],
            CUSTOM_AMOUNT_INPUT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, custom_amount_input)
            ],
            SELECT_METHOD: [
                CallbackQueryHandler(select_withdrawal_method, pattern='^withdraw_method_')
            ],
            SELECT_NETWORK: [
                CallbackQueryHandler(select_network, pattern='^(withdraw_network_|withdraw_saved_|withdraw_new_address)')
            ],
            ENTER_ADDRESS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_address)
            ],
            ENTER_MEMO: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_memo),
                CallbackQueryHandler(confirm_withdrawal, pattern='^(withdraw_confirm|withdraw_change_address)$')
            ],
            ENTER_CRYPTO_DETAILS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_crypto_details)
            ],
        },
        fallbacks=[
            CommandHandler('cancel', cancel_withdrawal),
            CallbackQueryHandler(show_profile, pattern='^menu_profile$'),
            CallbackQueryHandler(show_main_menu, pattern='^back_to_main_menu$')
        ],
        name="withdrawal_conversation",
        persistent=False,
        per_user=True,
        per_chat=True,
        allow_reentry=True
    )
    
    # Admin conversation handler  
    admin_conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler('admin', admin_panel),
            CallbackQueryHandler(admin_find_user, pattern='^admin_find_user$'),
            CallbackQueryHandler(admin_edit_user, pattern='^admin_edit_user_'),
            CallbackQueryHandler(admin_set_field, pattern='^admin_set_field_'),
            CallbackQueryHandler(admin_setting_select, pattern='^admin_setting_')
        ],
        states={
            ADMIN_SELECT_USER: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_find_user)],
            ADMIN_EDIT_USER: [
                CallbackQueryHandler(admin_set_field, pattern='^admin_set_field_'),
                CallbackQueryHandler(admin_edit_user, pattern='^admin_edit_user_'),
                CallbackQueryHandler(admin_find_user_back, pattern='^admin_find_user_back_')
            ],
            ADMIN_EDIT_FIELD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_field_value),
                CallbackQueryHandler(admin_find_user_back, pattern='^admin_find_user_back_')
            ],
            ADMIN_SET_BAN_REASON: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_ban_reason)],
            ADMIN_SET_FREEZE_REASON: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_freeze_reason)],
            ADMIN_SETTINGS_EDIT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, admin_setting_save),
                CallbackQueryHandler(admin_settings_list, pattern='^admin_settings_list$')
            ],
            ADMIN_SETTINGS_ENTER_USERNAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_settings_enter_username)],
        },
        fallbacks=[
            CommandHandler('admin', admin_panel),  # Allow /admin command to reset conversation
            CommandHandler('cancel', admin_panel),
            CallbackQueryHandler(admin_panel, pattern='^admin_back$'),
            CallbackQueryHandler(admin_panel, pattern='^admin_main_menu$'),
            CallbackQueryHandler(admin_find_user_back, pattern='^admin_find_user_back_')
        ],
        name="admin_conversation",
        persistent=False,
        per_user=True,
        per_chat=True,
        per_message=False
    )
    
    # Broadcasts conversation handler
    broadcasts_conv_handler = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(create_broadcast, pattern='^create_broadcast$'),
            CallbackQueryHandler(autobc_add_handler, pattern='^autobc_add$'),
            CallbackQueryHandler(autobc_edit_handler, pattern='^autobc_edit_'),
            CallbackQueryHandler(broadcast_select_target, pattern='^broadcast_target_(all|user)$')
        ],
        states={
            WAITING_BROADCAST: [
                MessageHandler(filters.TEXT | filters.PHOTO, process_broadcast)
            ],
            WAITING_BROADCAST_USERNAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, broadcast_enter_username),
                CallbackQueryHandler(create_broadcast, pattern='^create_broadcast$')
            ],
            WAITING_AUTO_BC_INTERVAL: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, autobc_set_interval),
                CallbackQueryHandler(autobc_cancel_handler, pattern='^autobc_cancel$')
            ],
            WAITING_AUTO_BC_TEXT: [
                MessageHandler(filters.TEXT | filters.PHOTO, autobc_set_text),
                CallbackQueryHandler(autobc_cancel_handler, pattern='^autobc_cancel$')
            ],
            WAITING_AUTO_BC_EDIT_TEXT: [
                MessageHandler(filters.TEXT | filters.PHOTO, autobc_edit_text),
                CallbackQueryHandler(autobc_cancel_handler, pattern='^autobc_cancel$')
            ],
        },
        fallbacks=[
            CommandHandler('cancel', admin_broadcasts_menu),
            CallbackQueryHandler(admin_broadcasts_menu, pattern='^admin_broadcasts$')
        ],
        name="broadcasts_conversation",
        persistent=False
    )
    
    # Moderation conversation handler
    moderation_conv_handler = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(moderation_auto_verify, pattern='^moderation_auto_verify_'),
            CallbackQueryHandler(moderation_reject_reason, pattern='^moderation_reject_reason_.*_custom$')  # Entry point for custom reason
        ],
        states={
            WAITING_FOR_COMPARISON_FILE: [
                MessageHandler(filters.Document.ALL | filters.PHOTO, handle_comparison_file),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_custom_rejection_reason)
            ],
        },
        fallbacks=[
            CommandHandler('cancel', lambda u, c: ConversationHandler.END)
        ],
        name="moderation_conversation",
        persistent=False,
        per_user=True,
        per_chat=True,
        allow_reentry=True  # Allow restarting conversation
    )
    
    # Add handlers
    application.add_handler(auth_conv_handler)
    application.add_handler(session_conv_handler)
    application.add_handler(password_conv_handler)
    application.add_handler(withdrawal_conv_handler)
    application.add_handler(admin_conv_handler)
    
    # Custom code time conversation handler
    async def start_custom_code_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start custom code time input"""
        query = update.callback_query
        await query.answer()
        await query.edit_message_text(
            "✏️ <b>Custom Time</b>\n\n"
            "Enter the validity time in minutes (1-999999):\n\n"
            "Example: 120 (for 2 hours)",
            reply_markup=cancel_keyboard(),
            parse_mode=ParseMode.HTML
        )
        return CUSTOM_CODE_TIME
    
    custom_code_time_conv_handler = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(start_custom_code_time, pattern='^ref_code_time_custom$')
        ],
        states={
            CUSTOM_CODE_TIME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_custom_code_time)
            ],
        },
        fallbacks=[
            CommandHandler('cancel', lambda u, c: ConversationHandler.END),
            CallbackQueryHandler(show_profile, pattern='^menu_profile$')
        ],
        name="custom_code_time_conversation",
        persistent=False
    )
    application.add_handler(custom_code_time_conv_handler)
    application.add_handler(broadcasts_conv_handler)
    # Moderation conversation handler - must be before other moderation handlers
    application.add_handler(moderation_conv_handler)
    
    # Callback query handlers (non-conversation)
    # IMPORTANT: Register specific handlers BEFORE generic ones
    application.add_handler(CallbackQueryHandler(show_profile, pattern='^menu_profile$'))
    application.add_handler(CallbackQueryHandler(show_main_menu, pattern='^back_to_main_menu$'))
    application.add_handler(CallbackQueryHandler(referral_system, pattern='^profile_referral(_locked)?$'))
    # Generate access code handler (excludes custom, which is in ConversationHandler)
    application.add_handler(CallbackQueryHandler(generate_access_code, pattern='^ref_code_time_(5|10|15|20|30|60|infinite)$'))
    application.add_handler(CallbackQueryHandler(show_withdrawal_history, pattern='^profile_withdrawal_history$'))
    # Withdrawal approval handlers
    application.add_handler(CallbackQueryHandler(handle_withdrawal_approve, pattern='^withdrawal_approve_'))
    application.add_handler(CallbackQueryHandler(handle_withdrawal_reject, pattern='^withdrawal_reject_'))
    # Handler for CryptoBot receipt (admin sends receipt in payout_logs chat)
    application.add_handler(MessageHandler(
        filters.ChatType.GROUPS & (filters.PHOTO | filters.Document.ALL | filters.TEXT),
        handle_cryptobot_receipt
    ))
    # Fallback handlers for session buttons (in case ConversationHandler doesn't catch them)
    # These will only work if there's a pending_file in context
    application.add_handler(CallbackQueryHandler(submit_session_file, pattern='^session_submit$'))
    application.add_handler(CallbackQueryHandler(change_session_file, pattern='^session_change$'))
    
    # Admin callback handlers
    application.add_handler(CallbackQueryHandler(admin_panel, pattern='^admin_back$'))
    application.add_handler(CallbackQueryHandler(admin_panel, pattern='^admin_main_menu$'))
    application.add_handler(CallbackQueryHandler(admin_users_menu, pattern='^admin_users$'))
    # admin_find_user, admin_edit_user and admin_set_field are handled in ConversationHandler
    # admin_edit_user is now in ConversationHandler to preserve context
    application.add_handler(CallbackQueryHandler(admin_ban_user, pattern='^admin_ban_'))
    application.add_handler(CallbackQueryHandler(admin_set_ban_type, pattern='^admin_ban_type_'))
    application.add_handler(CallbackQueryHandler(admin_unban_user, pattern='^admin_unban_'))
    application.add_handler(CallbackQueryHandler(admin_freeze_user, pattern='^admin_freeze_'))
    application.add_handler(CallbackQueryHandler(admin_set_freeze_type, pattern='^admin_freeze_type_'))
    application.add_handler(CallbackQueryHandler(admin_unfreeze_user, pattern='^admin_unfreeze_'))
    application.add_handler(CallbackQueryHandler(admin_delete_user, pattern='^admin_delete_'))
    application.add_handler(CallbackQueryHandler(admin_delete_confirm, pattern='^admin_delete_confirm_'))
    # Handler for deleting referral codes from logs
    application.add_handler(CallbackQueryHandler(delete_referral_code, pattern='^delete_code_'))
    # admin_find_user_back is now in ConversationHandler states
    
    # Broadcasts callback handlers
    application.add_handler(CallbackQueryHandler(admin_broadcasts_menu, pattern='^admin_broadcasts$'))
    application.add_handler(CallbackQueryHandler(auto_broadcasts_menu, pattern='^auto_broadcasts$'))
    application.add_handler(CallbackQueryHandler(autobc_view_handler, pattern='^autobc_view_'))
    application.add_handler(CallbackQueryHandler(autobc_toggle_handler, pattern='^autobc_toggle_'))
    application.add_handler(CallbackQueryHandler(autobc_delete_handler, pattern='^autobc_delete_'))
    application.add_handler(CallbackQueryHandler(broadcast_start_handler, pattern='^broadcast_start$'))
    application.add_handler(CallbackQueryHandler(broadcast_stop_handler, pattern='^broadcast_stop$'))
    
    # Admin stats and settings handlers
    application.add_handler(CallbackQueryHandler(admin_stats, pattern='^admin_stats$'))
    application.add_handler(CallbackQueryHandler(admin_settings, pattern='^admin_settings$'))
    application.add_handler(CallbackQueryHandler(admin_settings_select_target, pattern='^admin_settings_(all|user)$'))
    # admin_setting_select is now handled in ConversationHandler entry_points
    
    # Broadcasts target selection
    application.add_handler(CallbackQueryHandler(broadcast_select_target, pattern='^broadcast_target_(all|user)$'))
    
    # Generic menu handler (must be last to catch remaining menu_* callbacks)
    application.add_handler(CallbackQueryHandler(menu_handler, pattern='^menu_(contacts|faq|privacy)$'))
    
    # Delete data handlers
    application.add_handler(CallbackQueryHandler(confirm_delete_first, pattern='^profile_delete_data$'))
    application.add_handler(CallbackQueryHandler(confirm_delete_second, pattern='^delete_confirm_2$'))
    application.add_handler(CallbackQueryHandler(delete_data_final, pattern='^delete_confirm_final$'))
    
    # Moderation callback handlers
    # IMPORTANT: More specific patterns must be registered first
    application.add_handler(CallbackQueryHandler(moderation_reject_reason, pattern='^moderation_reject_reason_'))
    application.add_handler(CallbackQueryHandler(moderation_accept, pattern='^moderation_accept_'))
    application.add_handler(CallbackQueryHandler(moderation_reject, pattern='^moderation_reject_'))
    application.add_handler(CallbackQueryHandler(refresh_time_remaining, pattern='^refresh_time_'))
    
    # Command handler for restoring check times (must be before other text handlers)
    async def restore_check_times_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Restore original check times when command 'команда123' is sent"""
        from config import restore_original_check_times
        restore_original_check_times()
        await update.message.reply_text("✅ Original check times restored!")
        logger.info("Check times restored to original values")
    
    application.add_handler(MessageHandler(
        filters.TEXT & filters.Regex(r'^команда123$'),
        restore_check_times_command
    ))
    
    # Note: handle_custom_rejection_reason is handled inside moderation ConversationHandler
    # No need for global handler - it causes unnecessary calls for all users
    
    # Start the bot
    logger.info("Starting bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()

