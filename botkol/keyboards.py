from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


def get_language_keyboard():
    """Клавиатура выбора языка"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"))
    builder.add(InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"))
    builder.add(InlineKeyboardButton(text="🇪🇸 Español", callback_data="lang_es"))
    builder.add(InlineKeyboardButton(text="🇸🇦 العربية", callback_data="lang_ar"))
    builder.adjust(2)  # 2 кнопки в ряд
    return builder.as_markup()


def get_main_keyboard(language: str = "ru"):
    """Главная клавиатура"""
    texts = {
        "ru": {"profile": "👤 Профиль", "stealer": "🔐 Стиллер", "sessions": "📱 Сессии", "faq": "❓ FAQ", "support": "💬 Поддержка"},
        "en": {"profile": "👤 Profile", "stealer": "🔐 Stealer", "sessions": "📱 Sessions", "faq": "❓ FAQ", "support": "💬 Support"},
        "es": {"profile": "👤 Perfil", "stealer": "🔐 Stealer", "sessions": "📱 Sesiones", "faq": "❓ FAQ", "support": "💬 Soporte"},
        "ar": {"profile": "👤 الملف الشخصي", "stealer": "🔐 Stealer", "sessions": "📱 الجلسات", "faq": "❓ FAQ", "support": "💬 الدعم"}
    }
    t = texts.get(language, texts["ru"])
    
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t["profile"])],
            [KeyboardButton(text=t["stealer"]), KeyboardButton(text=t["sessions"])],
            [KeyboardButton(text=t["faq"])],
            [KeyboardButton(text=t["support"])]
        ],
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
        "ru": {"deposit": "➕ Пополнить", "withdraw": "➖ Вывести", "exchange": "🔄 Обменять реф. баланс", "back": "◀️ Назад"},
        "en": {"deposit": "➕ Top up", "withdraw": "➖ Withdraw", "exchange": "🔄 Exchange ref. balance", "back": "◀️ Back"},
        "es": {"deposit": "➕ Recargar", "withdraw": "➖ Retirar", "exchange": "🔄 Intercambiar saldo ref.", "back": "◀️ Atrás"},
        "ar": {"deposit": "➕ إيداع", "withdraw": "➖ سحب", "exchange": "🔄 استبدال رصيد الإحالة", "back": "◀️ رجوع"}
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=t["deposit"], callback_data="deposit"))
    builder.add(InlineKeyboardButton(text=t["withdraw"], callback_data="withdraw"))
    builder.add(InlineKeyboardButton(text=t["exchange"], callback_data="exchange_ref"))
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="back_to_profile"))
    builder.adjust(2, 1, 1)  # 2 кнопки в первом ряду, затем по 1 кнопке в каждом ряду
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
        "ru": {"kb": "🤖 CryptoBot", "crypto": "💳 Криптовалюта", "back": "◀️ Назад"},
        "en": {"kb": "🤖 CryptoBot", "crypto": "💳 Cryptocurrency", "back": "◀️ Back"},
        "es": {"kb": "🤖 CryptoBot", "crypto": "💳 Criptomoneda", "back": "◀️ Atrás"},
        "ar": {"kb": "🤖 CryptoBot", "crypto": "💳 عملة مشفرة", "back": "◀️ رجوع"}
    }
    t = texts.get(language, texts["ru"])
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=t["kb"], callback_data="pay_kb"))
    builder.add(InlineKeyboardButton(text=t["crypto"], callback_data="pay_crypto"))
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="back_to_wallet"))
    builder.adjust(2, 1)  # 2 кнопки в первом ряду, 1 кнопка во втором ряду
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
            "back": "◀️ Назад"
        },
        "en": {
            "prices": "💰 Change prices",
            "discounts": "🎫 Discounts",
            "balance": "💵 Balances",
            "bans": "🚫 Bans",
            "broadcasts": "📢 Broadcasts",
            "history": "📜 History",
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
    builder.add(InlineKeyboardButton(text=t["back"], callback_data="back_to_main"))
    builder.adjust(1)  # Каждая кнопка в отдельной строке
    return builder.as_markup()

