from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

from translations import get_text


def get_language_keyboard():
    """Клавиатура выбора языка"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"))
    builder.add(InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"))
    builder.add(InlineKeyboardButton(text="🇪🇸 Español", callback_data="lang_es"))
    builder.add(InlineKeyboardButton(text="🇸🇦 العربية", callback_data="lang_ar"))
    builder.adjust(2)  # 2 кнопки в ряд
    return builder.as_markup()


def get_main_keyboard(language: str = "ru", user_id: int = None, admin_ids: list = None):
    """Главная клавиатура"""
    texts = {
        "ru": {
            "admin_panel": "🔧 Админ-панель",
            "profile": "👤 Профиль",
            "stealer": "🔐 Software",
            "sessions": "📱 Сессии",
            "traffic": "📊 Трафик для software",
            "referral_info": "🤝 Реферальная система",
            "faq": "❓ FAQ",
            "privacy": "📜 Политика конфиденциальности",
            "support": "💬 Поддержка"
        },
        "en": {
            "admin_panel": "🔧 Admin Panel",
            "profile": "👤 Profile",
            "stealer": "🔐 Software",
            "sessions": "📱 Sessions",
            "traffic": "📊 Traffic for software",
            "referral_info": "🤝 Referral system",
            "faq": "❓ FAQ",
            "privacy": "📜 Privacy Policy",
            "support": "💬 Support"
        },
        "es": {
            "admin_panel": "🔧 Panel de Administración",
            "profile": "👤 Perfil",
            "stealer": "🔐 Software",
            "sessions": "📱 Sesiones",
            "traffic": "📊 Tráfico para software",
            "referral_info": "🤝 Sistema de referidos",
            "faq": "❓ FAQ",
            "privacy": "📜 Política de privacidad",
            "support": "💬 Soporte"
        },
        "ar": {
            "admin_panel": "🔧 لوحة الإدارة",
            "profile": "👤 الملف الشخصي",
            "stealer": "🔐 Software",
            "sessions": "📱 الجلسات",
            "traffic": "📊 حركة المرور للـ software",
            "referral_info": "🤝 نظام الإحالات",
            "faq": "❓ FAQ",
            "privacy": "📜 سياسة الخصوصية",
            "support": "💬 الدعم"
        }
    }
    t = texts.get(language, texts["ru"])
    
    # Формируем клавиатуру
    keyboard_rows = []
    
    # Добавляем кнопку админ-панели в самом верху, если пользователь админ
    is_admin = admin_ids and user_id and user_id in admin_ids
    if is_admin:
        keyboard_rows.append([KeyboardButton(text=t["admin_panel"])])
    
    # Остальные кнопки
    keyboard_rows.append([KeyboardButton(text=t["profile"])])
    keyboard_rows.append([KeyboardButton(text=t["stealer"]), KeyboardButton(text=t["sessions"])])
    keyboard_rows.append([KeyboardButton(text=t["traffic"])])
    keyboard_rows.append([KeyboardButton(text=t["referral_info"])])
    keyboard_rows.append([KeyboardButton(text=t["faq"]), KeyboardButton(text=t["privacy"])])
    keyboard_rows.append([KeyboardButton(text=t["support"])])
    
    keyboard = ReplyKeyboardMarkup(
        keyboard=keyboard_rows,
        resize_keyboard=True
    )
    return keyboard


def get_profile_keyboard(language: str = "ru"):
    """Клавиатура профиля"""
    texts = {
        "ru": {"wallet": "💳 Кошелёк", "lang": "🌐 Смена языка", "ref": "👥 Реферальная программа"},
        "en": {"wallet": "💳 Wallet", "lang": "🌐 Change language", "ref": "👥 Referral program"},
        "es": {"wallet": "💳 Cartera", "lang": "🌐 Cambiar idioma", "ref": "👥 Programa de referidos"},
        "ar": {"wallet": "💳 المحفظة", "lang": "🌐 تغيير اللغة", "ref": "👥 برنامج الإحالة"}
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=t["wallet"], callback_data="wallet"))
    builder.add(InlineKeyboardButton(text=t["ref"], callback_data="referral"))
    builder.add(InlineKeyboardButton(text=t["lang"], callback_data="change_lang"))
    builder.adjust(1)  # По одной кнопке в каждом ряду (вертикально)
    return builder.as_markup()


def get_wallet_keyboard(language: str = "ru"):
    """Клавиатура кошелька"""
    texts = {
        "ru": {"deposit": "➕ Пополнить", "exchange": "🔄 Обменять реф. баланс", "back": "◀️ Назад"},
        "en": {"deposit": "➕ Top up", "exchange": "🔄 Exchange ref. balance", "back": "◀️ Back"},
        "es": {"deposit": "➕ Recargar", "exchange": "🔄 Intercambiar saldo ref.", "back": "◀️ Atrás"},
        "ar": {"deposit": "➕ إيداع", "exchange": "🔄 استبدال رصيد الإحالة", "back": "◀️ رجوع"}
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=t["deposit"], callback_data="deposit"))
    builder.add(InlineKeyboardButton(text=t["exchange"], callback_data="exchange_ref"))
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="back_to_profile"))
    builder.adjust(1, 1, 1)  # Каждая кнопка в отдельной строке
    return builder.as_markup()


def get_exchange_keyboard(ref_balance: float, language: str = "ru"):
    """Клавиатура обмена реферального баланса"""
    texts = {
        "ru": {"own": "💵 Своё значение", "all": "💰 Вся сумма", "back": "◀️ Назад"},
        "en": {"own": "💵 Own value", "all": "💰 Full amount", "back": "◀️ Back"},
        "es": {"own": "💵 Valor propio", "all": "💰 Monto completo", "back": "◀️ Atrás"},
        "ar": {"own": "💵 القيمة الخاصة", "all": "💰 المبلغ الكامل", "back": "◀️ رجوع"}
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=t["own"], callback_data="exchange_own"))
    builder.add(InlineKeyboardButton(text=t["all"], callback_data=f"exchange_all_{ref_balance}"))
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="back_to_wallet"))
    builder.adjust(1)  # По одной кнопке в каждом ряду
    return builder.as_markup()


def get_payment_keyboard(language: str = "ru"):
    """Клавиатура оплаты"""
    texts = {
        "ru": {"kb": "🤖 CryptoBot", "crypto": "💳 Криптовалюта", "manager": "👤 Менеджер", "back": "◀️ Назад"},
        "en": {"kb": "🤖 CryptoBot", "crypto": "💳 Cryptocurrency", "manager": "👤 Manager", "back": "◀️ Back"},
        "es": {"kb": "🤖 CryptoBot", "crypto": "💳 Criptomoneda", "manager": "👤 Gerente", "back": "◀️ Atrás"},
        "ar": {"kb": "🤖 CryptoBot", "crypto": "💳 عملة مشفرة", "manager": "👤 المدير", "back": "◀️ رجوع"}
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=t["kb"], callback_data="pay_kb"))
    builder.add(InlineKeyboardButton(text=t["crypto"], callback_data="pay_crypto"))
    builder.add(InlineKeyboardButton(text=t["manager"], callback_data="manager_menu"))
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="back_to_wallet"))
    builder.adjust(2, 1, 1)  # 2 кнопки в первом ряду, затем по 1 кнопке
    return builder.as_markup()


def get_manager_keyboard(language: str = "ru"):
    """Клавиатура менеджера"""
    texts = {
        "ru": {"contact": "💬 Связаться", "back": "◀️ Назад"},
        "en": {"contact": "💬 Contact", "back": "◀️ Back"},
        "es": {"contact": "💬 Contactar", "back": "◀️ Atrás"},
        "ar": {"contact": "💬 اتصل", "back": "◀️ رجوع"}
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=t["contact"], url="https://t.me/IDYaManager"))
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="deposit"))
    builder.adjust(1, 1)  # По 1 кнопке в каждом ряду
    return builder.as_markup()


def get_crypto_network_keyboard(language: str = "ru"):
    """Клавиатура выбора сети для криптовалюты"""
    texts = {
        "ru": {"back": "◀️ Назад"},
        "en": {"back": "◀️ Back"},
        "es": {"back": "◀️ Atrás"},
        "ar": {"back": "◀️ رجوع"}
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="TRC20", callback_data="network_TRC20"))
    builder.add(InlineKeyboardButton(text="TON", callback_data="network_TON"))
    builder.add(InlineKeyboardButton(text="BEP20", callback_data="network_BEP20"))
    builder.add(InlineKeyboardButton(text="ETH", callback_data="network_ETH"))
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="back_to_wallet"))
    builder.adjust(2, 2, 1)  # 2 кнопки в первых двух рядах, 1 кнопка в последнем
    return builder.as_markup()


def get_accounts_keyboard(accounts, language: str = "ru"):
    """Клавиатура выбора аккаунта"""
    texts = {
        "ru": {"back": "◀️ Назад"},
        "en": {"back": "◀️ Back"},
        "es": {"back": "◀️ Atrás"},
        "ar": {"back": "◀️ رجوع"}
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    for account in accounts:
        builder.add(InlineKeyboardButton(
            text=f"{account['name']} - {account['price']}$",
            callback_data=f"buy_account_{account['id']}"
        ))
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="back_to_main"))
    return builder.as_markup()


def get_session_quantity_keyboard(language: str = "ru"):
    """Клавиатура выбора количества сессий"""
    texts = {
        "ru": {"custom": "✏️ Свой вариант", "back": "◀️ Назад"},
        "en": {"custom": "✏️ Custom", "back": "◀️ Back"},
        "es": {"custom": "✏️ Personalizado", "back": "◀️ Atrás"},
        "ar": {"custom": "✏️ مخصص", "back": "◀️ رجوع"}
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    # Кнопки в 2 колонки: 1, 5, 10, 20, 30, 40
    builder.add(InlineKeyboardButton(text="1", callback_data="session_qty_1"))
    builder.add(InlineKeyboardButton(text="5", callback_data="session_qty_5"))
    builder.add(InlineKeyboardButton(text="10", callback_data="session_qty_10"))
    builder.add(InlineKeyboardButton(text="20", callback_data="session_qty_20"))
    builder.add(InlineKeyboardButton(text="30", callback_data="session_qty_30"))
    builder.add(InlineKeyboardButton(text="40", callback_data="session_qty_40"))
    builder.add(InlineKeyboardButton(text=t["custom"], callback_data="session_qty_custom"))
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="back_to_main"))
    builder.adjust(2, 2, 2, 1, 1)  # 2 колонки для первых трех рядов, затем по 1
    return builder.as_markup()


def get_referral_keyboard(language: str = "ru"):
    """Клавиатура реферальной программы"""
    texts = {
        "ru": {"back": "◀️ Назад в профиль"},
        "en": {"back": "◀️ Back to profile"},
        "es": {"back": "◀️ Volver al perfil"},
        "ar": {"back": "◀️ العودة إلى الملف الشخصي"}
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="back_to_profile"))
    return builder.as_markup()


def get_admin_keyboard(language: str = "ru"):
    """Клавиатура админ-панели"""
    texts = {
        "ru": {
            "prices": "💰 Изменить цены",
            "discounts": "🎫 Скидки",
            "balance": "💵 Балансы",
            "bans": "🚫 Баны",
            "broadcasts": "📢 Бродкасты",
            "history": "📜 История",
            "check": "🔍 Чек",
            "back": "◀️ Назад"
        },
        "en": {
            "prices": "💰 Change prices",
            "discounts": "🎫 Discounts",
            "balance": "💵 Balances",
            "bans": "🚫 Bans",
            "broadcasts": "📢 Broadcasts",
            "history": "📜 History",
            "check": "🔍 Check",
            "back": "◀️ Back"
        }
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=t["prices"], callback_data="admin_prices"))
    builder.add(InlineKeyboardButton(text=t["discounts"], callback_data="admin_discounts"))
    builder.add(InlineKeyboardButton(text=t["balance"], callback_data="admin_balance"))
    builder.add(InlineKeyboardButton(text=t["bans"], callback_data="admin_bans"))
    builder.add(InlineKeyboardButton(text=t["broadcasts"], callback_data="admin_broadcasts"))
    builder.add(InlineKeyboardButton(text=t["history"], callback_data="admin_history"))
    builder.add(InlineKeyboardButton(text=t["check"], callback_data="admin_check"))
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="back_to_main"))
    builder.adjust(1)  # Каждая кнопка в отдельной строке
    return builder.as_markup()


def get_cancel_inline_keyboard(language: str = "ru", callback_data: str = "cancel_input"):
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=get_text("cancel", language), callback_data=callback_data))
    builder.adjust(1)
    return builder.as_markup()

