TRANSLATIONS = {
    "ru": {
        "start": "👋 Добро пожаловать в магазин!\n\nВыберите язык:",
        "welcome_back": """👋 <b>Добро пожаловать в наш магазин!</b>

📱 <i>Используйте кнопки внизу для навигации:</i>

• 👤 <b>Профиль</b> - ваша информация и баланс
• 🔐 <b>Стиллер</b> - мощный инструмент для сбора данных
• 📱 <b>Сессии</b> - готовые сессии для работы
• ❓ <b>FAQ</b> - часто задаваемые вопросы
• 💬 <b>Поддержка</b> - связь с нами

<i>Выберите нужный раздел на клавиатуре ниже 👇</i>""",
        "profile": """👤 <b>Информация</b>
├ Никнейм: {username}
├ ID: <code>{user_id}</code>
╰ Куплено аккаунтов: <b>{accounts_bought}</b>

🏦 <b>Финансы</b>
├ Баланс: <b>{balance} $</b>
├ Количество рефералов: <b>{ref_count}</b>
╰ Реферальный баланс: <b>{ref_balance} $</b>""",
        "wallet": """💳 <b>Кошелёк</b>

├ Баланс: <b>{balance} $</b>
╰ Реферальный баланс: <b>{ref_balance} $</b>""",
        "stealer": """🔐 <b>Стиллер</b>

{description}

💰 <b>Цена:</b> <code>5000$</code>
⏰ <b>Доступ на месяц</b>

<i>[Видео с TikTok бота]</i>""",
        "sessions": "📱 <b>Сессии</b>\n\n<i>Выберите тип сессий:</i>",
        "faq": "❓ <b>Часто задаваемые вопросы</b>\n\n<i>Здесь будет FAQ</i>",
        "support": "💬 <b>Поддержка</b>\n\n<i>@your_support_username</i>",
        "not_subscribed": "❌ Вы не подписаны на каналы!\n\nПодпишитесь, чтобы продолжить.",
        "channel_button": "📢 Канал",
        "reviews_button": "⭐ Отзывы",
        "insufficient_balance": "❌ <b>Недостаточно средств!</b>\n\nВаш баланс: <b>{balance} $</b>\nТребуется: <b>{required} $</b>",
        "deposit": "💳 <b>Пополнение баланса</b>\n\n<i>Выберите способ оплаты:</i>",
        "withdraw": "➖ <b>Вывод средств</b>\n\nМинимальная сумма вывода: <b>100 $</b>\n\n<i>Введите сумму для вывода:</i>",
        "exchange_ref": "🔄 <b>Обмен реферального баланса</b>\n\nВаш реферальный баланс: <b>{ref_balance} $</b>\n\n<i>Выберите сумму для обмена:</i>",
        "exchange_success": "✅ <b>Успешно обменено {amount} $</b>",
        "exchange_error": "❌ <b>Ошибка обмена.</b> Проверьте баланс.",
        "referral": """👥 <b>Реферальная программа</b>

📊 <b>Статистика:</b>
├ Всего рефералов: <b>{total_refs}</b>
├ Купили аккаунты: <b>{bought_count}</b>
├ Сумма покупок: <b>{total_bought} $</b>
├ Заработано всего: <b>{total_earned} $</b>
╰ Заработано за месяц: <b>{month_earned} $</b>

🔗 <b>Ваша реферальная ссылка:</b>
<code>https://t.me/{bot_username}?start=ref{user_id}</code>""",
        "language_changed": "✅ Язык изменён на {language}",
        "account_bought": "✅ Аккаунт успешно куплен!",
        "admin_panel": "🔧 Админ-панель",
        "user_banned": "✅ Пользователь забанен",
        "user_unbanned": "✅ Пользователь разбанен",
        "balance_updated": "✅ Баланс обновлён",
        "username_not_set": "Не указан",
        "payment_kb": "CryptoBot",
        "payment_crypto": "Криптовалюта",
        "deposit_through": "💳 <b>Пополнение через {payment_type}</b>\n\n<i>Введите сумму пополнения:</i>",
        "amount_must_be_positive": "❌ Сумма должна быть больше 0",
        "deposit_request_created": "✅ Заявка на пополнение {amount} $ создана.\nОжидайте подтверждения администратора.",
        "enter_correct_amount": "❌ Введите корректную сумму",
        "min_withdrawal": "❌ Минимальная сумма вывода: 100 $",
        "withdrawal_request_created": "✅ Заявка на вывод {amount} $ создана.\nОжидайте обработки администратором.",
        "no_ref_balance": "❌ У вас нет реферального баланса",
        "enter_exchange_amount": "<b>Введите сумму для обмена</b> (до <b>{max_amount} $</b>):",
        "enter_amount_range": "❌ <b>Введите сумму от 0 до {max_amount} $</b>",
        "no_sessions_available": "Пока нет доступных сессий.",
        "product_not_found": "❌ Продукт не найден",
        "main_menu": "Главное меню",
        "top_up_balance": "💳 Пополнить баланс",
        "banned_until": "❌ Вы забанены до {ban_until}\nПричина: {reason}",
        "banned_forever": "❌ Вы забанены навсегда\nПричина: {reason}",
        "transaction_deposit": "Пополнение через {payment_type}",
        "transaction_withdrawal": "Вывод средств",
        "transaction_ref_exchange": "Обмен реферального баланса",
        "transaction_purchase": "Покупка {product_name}",
        "transaction_ref_earn": "Реферал купил {product_name}",
        "stealer_description": """Стиллер - это мощный инструмент для сбора данных.
    
Возможности:
• Сбор паролей и cookies
• Сбор данных карт
• Сбор криптокошельков
• И многое другое""",
        "cryptobot_api_not_configured": "❌ CryptoBot API токен не настроен. Обратитесь к администратору.",
        "error_creating_invoice": "❌ Ошибка при создании счета. Попробуйте позже.",
        "cryptobot_deposit": """💳 <b>Пополнение баланса через CryptoBot</b>

💰 <b>Сумма к оплате:</b> ${total_with_fee:.2f} USDT
<i>(включая комиссию сервиса 3%)</i>

После оплаты нажмите кнопку "✅ Я оплатил".""",
        "crypto_deposit_choose_network": """💳 <b>Пополнение баланса криптовалютой</b>

💰 <b>Сумма:</b> {amount:.2f}

Выберите сеть для пополнения:""",
        "payment_not_found": "❌ Платеж не найден. Попробуйте начать пополнение заново.",
        "payment_data_error": "❌ Ошибка в данных платежа. Попробуйте начать пополнение заново.",
        "balance_already_topped_up": """✅ <b>Баланс уже был пополнен ранее!</b>

💰 <b>Пополнено:</b> {amount:.2f}
💵 <b>Текущий баланс:</b> {balance:.2f}""",
        "balance_topped_up_success": """✅ <b>Баланс успешно пополнен!</b>

💰 <b>Пополнено:</b> {amount:.2f}
💵 <b>Текущий баланс:</b> {balance:.2f}""",
        "balance_topped_up_alert": "✅ Баланс пополнен!",
        "balance_already_topped_up_alert": "✅ Баланс уже был пополнен!",
        "payment_not_paid": "❌ Платеж не найден или не оплачен. Пожалуйста, оплатите счет через CryptoBot.",
        "payment_check_error": "❌ Ошибка при проверке платежа. Попробуйте позже.",
        "cryptocloud_api_not_configured": "❌ CryptoCloud API не настроен. Обратитесь к администратору.",
        "creating_invoice": "⏳ Создание инвойса...",
        "cryptocloud_deposit_address": """💳 <b>Пополнение баланса через {network_name}</b>

💰 <b>Сумма к пополнению:</b> {amount:.2f}

📝 <b>Адрес для пополнения:</b>
<code>{wallet_address}</code>

📱 <b>Инструкция:</b>
1. Отправьте <b>{amount:.2f} USDT</b> на указанный адрес
2. После отправки нажмите "✅ Я оплатил"

⚠️ <b>Важно:</b>
• Отправляйте средства только на указанный адрес
• Используйте сеть <b>{network_name}</b>
• После отправки средств подтверждение может занять несколько минут
• Этот адрес постоянный для вас в сети {network_name}""",
        "okx_deposit_address": """💳 <b>Пополнение баланса через {network_name}</b>

💰 <b>Сумма к пополнению:</b> {amount:.2f}

📝 <b>Адрес для пополнения:</b>
<code>{wallet_address}</code>
{tag_section}
📱 <b>Инструкция:</b>
1. Откройте OKX Wallet или другой кошелек
2. Выберите сеть <b>{network_name}</b>
3. Отправьте <b>{amount:.2f}</b> на указанный адрес
4. После отправки нажмите "✅ Я оплатил"

⚠️ <b>Важно:</b>
• Отправляйте средства только на указанный адрес
• Используйте сеть <b>{network_name}</b>
• После отправки средств подтверждение может занять 10-30 минут""",
        "okx_deposit_tag": "\n🏷️ <b>Tag/Memo:</b>\n<code>{tag}</code>\n",
        "okx_payment_waiting": """⏳ <b>Ожидание подтверждения платежа</b>

💰 <b>Сумма:</b> {amount:.2f}
🌐 <b>Сеть:</b> {network_name}

📝 <b>Ваша заявка на пополнение отправлена на проверку.</b>

⏱️ <b>Обычно подтверждение занимает:</b>
• 10-30 минут для автоматической проверки
• До 24 часов для ручной проверки

💬 <b>Если платеж не подтвержден в течение 24 часов, обратитесь в поддержку.</b>""",
        "okx_payment_waiting_alert": "✅ Заявка отправлена на проверку. Ожидайте подтверждения.",
        "transaction_not_found": "❌ Транзакция не найдена. Начните пополнение заново.",
        "okx_verification_required": "Требуется верификация личности в OKX. Пожалуйста, пройдите верификацию в личном кабинете OKX для использования API.",
        "network_names": {
            "TRC20": "TRC20 (Tron) - USDT",
            "TON": "TON (The Open Network) - USDT",
            "BEP20": "BEP20 (Binance Smart Chain) - USDT",
            "ETH": "ETH (Ethereum) - USDT"
        },
        "i_paid": "✅ Я оплатил",
        "back_to_wallet": "◀️ Назад в кошелёк",
        "pay_button": "💸 Оплатить",
        "enter_session_quantity": "📱 <b>Введите количество сессий:</b>\n\n<i>Введите число от 1 и выше</i>",
        "invalid_quantity": "❌ Неверное количество. Введите положительное число.",
        "confirm_purchase": "✅ Подтвердить покупку",
        "cancel": "❌ Отмена",
    },
    "en": {
        "start": "👋 Welcome to the store!\n\nChoose language:",
        "welcome_back": """👋 <b>Welcome to our store!</b>

📱 <i>Use the buttons below to navigate:</i>

• 👤 <b>Profile</b> - your information and balance
• 🔐 <b>Stealer</b> - powerful data collection tool
• 📱 <b>Sessions</b> - ready-to-use sessions
• ❓ <b>FAQ</b> - frequently asked questions
• 💬 <b>Support</b> - contact us

<i>Choose the section you need on the keyboard below 👇</i>""",
        "profile": """👤 <b>Information</b>
├ Username: {username}
├ ID: <code>{user_id}</code>
╰ Accounts bought: <b>{accounts_bought}</b>

🏦 <b>Finances</b>
├ Balance: <b>{balance} $</b>
├ Referrals count: <b>{ref_count}</b>
╰ Referral balance: <b>{ref_balance} $</b>""",
        "wallet": """💳 <b>Wallet</b>

├ Balance: <b>{balance} $</b>
╰ Referral balance: <b>{ref_balance} $</b>""",
        "stealer": """🔐 <b>Stealer</b>

{description}

💰 <b>Price:</b> <code>$5000</code>
⏰ <b>Access for a month</b>

<i>[TikTok bot video]</i>""",
        "sessions": "📱 <b>Sessions</b>\n\n<i>Choose session type:</i>",
        "faq": "❓ <b>Frequently Asked Questions</b>\n\n<i>FAQ will be here</i>",
        "support": "💬 <b>Support</b>\n\n<i>@your_support_username</i>",
        "not_subscribed": "❌ You are not subscribed to the channel!\n\nSubscribe to continue.",
        "channel_button": "📢 Channel",
        "reviews_button": "⭐ Reviews",
        "insufficient_balance": "❌ <b>Insufficient funds!</b>\n\nYour balance: <b>{balance} $</b>\nRequired: <b>{required} $</b>",
        "deposit": "💳 <b>Top up balance</b>\n\n<i>Choose payment method:</i>",
        "withdraw": "➖ <b>Withdraw funds</b>\n\nMinimum withdrawal: <b>100 $</b>\n\n<i>Enter amount to withdraw:</i>",
        "exchange_ref": "🔄 <b>Exchange referral balance</b>\n\nYour referral balance: <b>{ref_balance} $</b>\n\n<i>Choose amount to exchange:</i>",
        "exchange_success": "✅ <b>Successfully exchanged {amount} $</b>",
        "exchange_error": "❌ <b>Exchange error.</b> Check your balance.",
        "referral": """👥 <b>Referral Program</b>

📊 <b>Statistics:</b>
├ Total referrals: <b>{total_refs}</b>
├ Bought accounts: <b>{bought_count}</b>
├ Purchase amount: <b>{total_bought} $</b>
├ Total earned: <b>{total_earned} $</b>
╰ Earned this month: <b>{month_earned} $</b>

🔗 <b>Your referral link:</b>
<code>https://t.me/{bot_username}?start=ref{user_id}</code>""",
        "language_changed": "✅ Language changed to {language}",
        "account_bought": "✅ Account successfully purchased!",
        "admin_panel": "🔧 Admin Panel",
        "user_banned": "✅ User banned",
        "user_unbanned": "✅ User unbanned",
        "balance_updated": "✅ Balance updated",
        "username_not_set": "Not set",
        "payment_kb": "CryptoBot",
        "payment_crypto": "Cryptocurrency",
        "deposit_through": "💳 <b>Top up via {payment_type}</b>\n\n<i>Enter top-up amount:</i>",
        "amount_must_be_positive": "❌ Amount must be greater than 0",
        "deposit_request_created": "✅ Deposit request for {amount} $ created.\nWait for administrator confirmation.",
        "enter_correct_amount": "❌ Enter a correct amount",
        "min_withdrawal": "❌ Minimum withdrawal amount: 100 $",
        "withdrawal_request_created": "✅ Withdrawal request for {amount} $ created.\nWait for administrator processing.",
        "no_ref_balance": "❌ You don't have a referral balance",
        "enter_exchange_amount": "<b>Enter amount to exchange</b> (up to <b>{max_amount} $</b>):",
        "enter_amount_range": "❌ <b>Enter amount from 0 to {max_amount} $</b>",
        "no_sessions_available": "No sessions available yet.",
        "product_not_found": "❌ Product not found",
        "main_menu": "Main menu",
        "top_up_balance": "💳 Top up balance",
        "banned_until": "❌ You are banned until {ban_until}\nReason: {reason}",
        "banned_forever": "❌ You are banned forever\nReason: {reason}",
        "transaction_deposit": "Top up via {payment_type}",
        "transaction_withdrawal": "Withdrawal of funds",
        "transaction_ref_exchange": "Exchange referral balance",
        "transaction_purchase": "Purchase {product_name}",
        "transaction_ref_earn": "Referral bought {product_name}",
        "stealer_description": """Stealer is a powerful data collection tool.
    
Features:
• Password and cookie collection
• Card data collection
• Cryptocurrency wallet collection
• And much more""",
        "cryptobot_api_not_configured": "❌ CryptoBot API token not configured. Contact administrator.",
        "error_creating_invoice": "❌ Error creating invoice. Please try again later.",
        "cryptobot_deposit": """💳 <b>Top up balance via CryptoBot</b>

💰 <b>Amount to pay:</b> ${total_with_fee:.2f} USDT
<i>(including 3% service fee)</i>

After payment, click the "✅ I paid" button.""",
        "crypto_deposit_choose_network": """💳 <b>Top up balance with cryptocurrency</b>

💰 <b>Amount:</b> {amount:.2f}

Choose network for top-up:""",
        "payment_not_found": "❌ Payment not found. Please start top-up again.",
        "payment_data_error": "❌ Payment data error. Please start top-up again.",
        "balance_already_topped_up": """✅ <b>Balance was already topped up earlier!</b>

💰 <b>Topped up:</b> {amount:.2f}
💵 <b>Current balance:</b> {balance:.2f}""",
        "balance_topped_up_success": """✅ <b>Balance successfully topped up!</b>

💰 <b>Topped up:</b> {amount:.2f}
💵 <b>Current balance:</b> {balance:.2f}""",
        "balance_topped_up_alert": "✅ Balance topped up!",
        "balance_already_topped_up_alert": "✅ Balance was already topped up!",
        "payment_not_paid": "❌ Payment not found or not paid. Please pay the invoice via CryptoBot.",
        "payment_check_error": "❌ Error checking payment. Please try again later.",
        "cryptocloud_api_not_configured": "❌ CryptoCloud API not configured. Contact administrator.",
        "creating_invoice": "⏳ Creating invoice...",
        "cryptocloud_deposit_address": """💳 <b>Top up balance via {network_name}</b>

💰 <b>Amount to top up:</b> {amount:.2f}

📝 <b>Deposit address:</b>
<code>{wallet_address}</code>

📱 <b>Instructions:</b>
1. Send <b>{amount:.2f} USDT</b> to the specified address
2. After sending, click "✅ I paid"

⚠️ <b>Important:</b>
• Send funds only to the specified address
• Use network <b>{network_name}</b>
• After sending funds, confirmation may take a few minutes
• This address is permanent for you in the {network_name} network""",
        "okx_deposit_address": """💳 <b>Top up balance via {network_name}</b>

💰 <b>Amount to top up:</b> {amount:.2f}

📝 <b>Deposit address:</b>
<code>{wallet_address}</code>
{tag_section}
📱 <b>Instructions:</b>
1. Open OKX Wallet or another wallet
2. Select network <b>{network_name}</b>
3. Send <b>{amount:.2f}</b> to the specified address
4. After sending, click "✅ I paid"

⚠️ <b>Important:</b>
• Send funds only to the specified address
• Use network <b>{network_name}</b>
• After sending funds, confirmation may take 10-30 minutes""",
        "okx_deposit_tag": "\n🏷️ <b>Tag/Memo:</b>\n<code>{tag}</code>\n",
        "okx_payment_waiting": """⏳ <b>Waiting for payment confirmation</b>

💰 <b>Amount:</b> {amount:.2f}
🌐 <b>Network:</b> {network_name}

📝 <b>Your top-up request has been sent for verification.</b>

⏱️ <b>Usually confirmation takes:</b>
• 10-30 minutes for automatic verification
• Up to 24 hours for manual verification

💬 <b>If payment is not confirmed within 24 hours, contact support.</b>""",
        "okx_payment_waiting_alert": "✅ Request sent for verification. Please wait for confirmation.",
        "transaction_not_found": "❌ Transaction not found. Please start top-up again.",
        "okx_verification_required": "Identity verification required in OKX. Please complete verification in OKX account to use API.",
        "network_names": {
            "TRC20": "TRC20 (Tron) - USDT",
            "TON": "TON (The Open Network) - USDT",
            "BEP20": "BEP20 (Binance Smart Chain) - USDT",
            "ETH": "ETH (Ethereum) - USDT"
        },
        "i_paid": "✅ I paid",
        "back_to_wallet": "◀️ Back to wallet",
        "pay_button": "💸 Pay",
        "enter_session_quantity": "📱 <b>Enter number of sessions:</b>\n\n<i>Enter a number from 1 and above</i>",
        "invalid_quantity": "❌ Invalid quantity. Enter a positive number.",
        "confirm_purchase": "✅ Confirm purchase",
        "cancel": "❌ Cancel",
    },
    "es": {
        "start": "👋 ¡Bienvenido a la tienda!\n\nElige idioma:",
        "welcome_back": """👋 <b>¡Bienvenido a nuestra tienda!</b>

📱 <i>Usa los botones de abajo para navegar:</i>

• 👤 <b>Perfil</b> - tu información y saldo
• 🔐 <b>Stealer</b> - herramienta poderosa de recopilación de datos
• 📱 <b>Sesiones</b> - sesiones listas para usar
• ❓ <b>FAQ</b> - preguntas frecuentes
• 💬 <b>Soporte</b> - contáctanos

<i>Elige la sección que necesitas en el teclado de abajo 👇</i>""",
        "profile": """👤 <b>Información</b>
├ Usuario: {username}
├ ID: <code>{user_id}</code>
╰ Cuentas compradas: <b>{accounts_bought}</b>

🏦 <b>Finanzas</b>
├ Saldo: <b>{balance} $</b>
├ Cantidad de referidos: <b>{ref_count}</b>
╰ Saldo de referidos: <b>{ref_balance} $</b>""",
        "wallet": """💳 <b>Cartera</b>

├ Saldo: <b>{balance} $</b>
╰ Saldo de referidos: <b>{ref_balance} $</b>""",
        "stealer": """🔐 <b>Stealer</b>

{description}

💰 <b>Precio:</b> <code>$5000</code>
⏰ <b>Acceso por un mes</b>

<i>[Video del bot de TikTok]</i>""",
        "sessions": "📱 <b>Sesiones</b>\n\n<i>Elige tipo de sesión:</i>",
        "faq": "❓ <b>Preguntas Frecuentes</b>\n\n<i>FAQ estará aquí</i>",
        "support": "💬 <b>Soporte</b>\n\n<i>@your_support_username</i>",
        "not_subscribed": "❌ ¡No estás suscrito al canal!\n\nSuscríbete para continuar.",
        "channel_button": "📢 Canal",
        "reviews_button": "⭐ Reseñas",
        "insufficient_balance": "❌ <b>¡Fondos insuficientes!</b>\n\nTu saldo: <b>{balance} $</b>\nRequerido: <b>{required} $</b>",
        "deposit": "💳 <b>Recargar saldo</b>\n\n<i>Elige método de pago:</i>",
        "withdraw": "➖ <b>Retirar fondos</b>\n\nRetiro mínimo: <b>100 $</b>\n\n<i>Ingresa el monto a retirar:</i>",
        "exchange_ref": "🔄 <b>Intercambiar saldo de referidos</b>\n\nTu saldo de referidos: <b>{ref_balance} $</b>\n\n<i>Elige el monto a intercambiar:</i>",
        "exchange_success": "✅ <b>Intercambiado exitosamente {amount} $</b>",
        "exchange_error": "❌ <b>Error de intercambio.</b> Verifica tu saldo.",
        "referral": """👥 <b>Programa de Referidos</b>

📊 <b>Estadísticas:</b>
├ Total de referidos: <b>{total_refs}</b>
├ Cuentas compradas: <b>{bought_count}</b>
├ Monto de compras: <b>{total_bought} $</b>
├ Total ganado: <b>{total_earned} $</b>
╰ Ganado este mes: <b>{month_earned} $</b>

🔗 <b>Tu enlace de referido:</b>
<code>https://t.me/{bot_username}?start=ref{user_id}</code>""",
        "language_changed": "✅ Idioma cambiado a {language}",
        "account_bought": "✅ ¡Cuenta comprada exitosamente!",
        "admin_panel": "🔧 Panel de Administración",
        "user_banned": "✅ Usuario baneado",
        "user_unbanned": "✅ Usuario desbaneado",
        "balance_updated": "✅ Saldo actualizado",
        "username_not_set": "No especificado",
        "payment_kb": "CryptoBot",
        "payment_crypto": "Criptomoneda",
        "deposit_through": "💳 <b>Recargar mediante {payment_type}</b>\n\n<i>Ingresa el monto a recargar:</i>",
        "amount_must_be_positive": "❌ El monto debe ser mayor que 0",
        "deposit_request_created": "✅ Solicitud de recarga de {amount} $ creada.\nEspera la confirmación del administrador.",
        "enter_correct_amount": "❌ Ingresa un monto correcto",
        "min_withdrawal": "❌ Monto mínimo de retiro: 100 $",
        "withdrawal_request_created": "✅ Solicitud de retiro de {amount} $ creada.\nEspera el procesamiento del administrador.",
        "no_ref_balance": "❌ No tienes saldo de referidos",
        "enter_exchange_amount": "<b>Ingresa el monto a intercambiar</b> (hasta <b>{max_amount} $</b>):",
        "enter_amount_range": "❌ <b>Ingresa un monto de 0 a {max_amount} $</b>",
        "no_sessions_available": "Aún no hay sesiones disponibles.",
        "product_not_found": "❌ Producto no encontrado",
        "main_menu": "Menú principal",
        "top_up_balance": "💳 Recargar saldo",
        "banned_until": "❌ Estás baneado hasta {ban_until}\nRazón: {reason}",
        "banned_forever": "❌ Estás baneado para siempre\nRazón: {reason}",
        "transaction_deposit": "Recarga mediante {payment_type}",
        "transaction_withdrawal": "Retiro de fondos",
        "transaction_ref_exchange": "Intercambio de saldo de referidos",
        "transaction_purchase": "Compra de {product_name}",
        "transaction_ref_earn": "Referido compró {product_name}",
        "stealer_description": """Stealer es una herramienta poderosa para recopilar datos.
    
Características:
• Recopilación de contraseñas y cookies
• Recopilación de datos de tarjetas
• Recopilación de billeteras de criptomonedas
• Y mucho más""",
        "cryptobot_api_not_configured": "❌ Token de API de CryptoBot no configurado. Contacta al administrador.",
        "error_creating_invoice": "❌ Error al crear factura. Por favor, intenta más tarde.",
        "cryptobot_deposit": """💳 <b>Recargar saldo mediante CryptoBot</b>

💰 <b>Monto a pagar:</b> ${total_with_fee:.2f} USDT
<i>(incluyendo comisión del servicio 3%)</i>

Después del pago, presiona el botón "✅ Pagué".""",
        "crypto_deposit_choose_network": """💳 <b>Recargar saldo con criptomoneda</b>

💰 <b>Monto:</b> {amount:.2f}

Elige la red para recargar:""",
        "payment_not_found": "❌ Pago no encontrado. Por favor, comienza la recarga de nuevo.",
        "payment_data_error": "❌ Error en los datos del pago. Por favor, comienza la recarga de nuevo.",
        "balance_already_topped_up": """✅ <b>¡El saldo ya fue recargado anteriormente!</b>

💰 <b>Recargado:</b> {amount:.2f}
💵 <b>Saldo actual:</b> {balance:.2f}""",
        "balance_topped_up_success": """✅ <b>¡Saldo recargado exitosamente!</b>

💰 <b>Recargado:</b> {amount:.2f}
💵 <b>Saldo actual:</b> {balance:.2f}""",
        "balance_topped_up_alert": "✅ ¡Saldo recargado!",
        "balance_already_topped_up_alert": "✅ ¡El saldo ya fue recargado!",
        "payment_not_paid": "❌ Pago no encontrado o no pagado. Por favor, paga la factura mediante CryptoBot.",
        "payment_check_error": "❌ Error al verificar el pago. Por favor, intenta más tarde.",
        "cryptocloud_api_not_configured": "❌ API de CryptoCloud no configurado. Contacta al administrador.",
        "creating_invoice": "⏳ Creando factura...",
        "cryptocloud_deposit_address": """💳 <b>Recargar saldo mediante {network_name}</b>

💰 <b>Monto a recargar:</b> {amount:.2f}

📝 <b>Dirección de depósito:</b>
<code>{wallet_address}</code>

📱 <b>Instrucciones:</b>
1. Envía <b>{amount:.2f} USDT</b> a la dirección especificada
2. Después de enviar, presiona "✅ Pagué"

⚠️ <b>Importante:</b>
• Envía fondos solo a la dirección especificada
• Usa la red <b>{network_name}</b>
• Después de enviar fondos, la confirmación puede tardar unos minutos
• Esta dirección es permanente para ti en la red {network_name}""",
        "okx_deposit_address": """💳 <b>Recargar saldo mediante {network_name}</b>

💰 <b>Monto a recargar:</b> {amount:.2f}

📝 <b>Dirección de depósito:</b>
<code>{wallet_address}</code>
{tag_section}
📱 <b>Instrucciones:</b>
1. Abre OKX Wallet u otro monedero
2. Selecciona la red <b>{network_name}</b>
3. Envía <b>{amount:.2f}</b> a la dirección especificada
4. Después de enviar, presiona "✅ Pagué"

⚠️ <b>Importante:</b>
• Envía fondos solo a la dirección especificada
• Usa la red <b>{network_name}</b>
• Después de enviar fondos, la confirmación puede tardar 10-30 minutos""",
        "okx_deposit_tag": "\n🏷️ <b>Tag/Memo:</b>\n<code>{tag}</code>\n",
        "okx_payment_waiting": """⏳ <b>Esperando confirmación del pago</b>

💰 <b>Monto:</b> {amount:.2f}
🌐 <b>Red:</b> {network_name}

📝 <b>Tu solicitud de recarga ha sido enviada para verificación.</b>

⏱️ <b>Generalmente la confirmación toma:</b>
• 10-30 minutos para verificación automática
• Hasta 24 horas para verificación manual

💬 <b>Si el pago no se confirma en 24 horas, contacta al soporte.</b>""",
        "okx_payment_waiting_alert": "✅ Solicitud enviada para verificación. Por favor, espera la confirmación.",
        "transaction_not_found": "❌ Transacción no encontrada. Por favor, comienza la recarga de nuevo.",
        "okx_verification_required": "Se requiere verificación de identidad en OKX. Por favor, completa la verificación en tu cuenta de OKX para usar la API.",
        "network_names": {
            "TRC20": "TRC20 (Tron) - USDT",
            "TON": "TON (The Open Network) - USDT",
            "BEP20": "BEP20 (Binance Smart Chain) - USDT",
            "ETH": "ETH (Ethereum) - USDT"
        },
        "i_paid": "✅ Pagué",
        "back_to_wallet": "◀️ Volver a la cartera",
        "pay_button": "💸 Pagar",
        "enter_session_quantity": "📱 <b>Ingrese el número de sesiones:</b>\n\n<i>Ingrese un número de 1 en adelante</i>",
        "invalid_quantity": "❌ Cantidad inválida. Ingrese un número positivo.",
        "confirm_purchase": "✅ Confirmar compra",
        "cancel": "❌ Cancelar",
    },
    "ar": {
        "start": "👋 مرحباً بك في المتجر!\n\nاختر اللغة:",
        "welcome_back": """👋 مرحباً بك في متجرنا!

📱 استخدم الأزرار أدناه للتنقل:
• 👤 الملف الشخصي - معلوماتك ورصيدك
• 🔐 Stealer - أداة قوية لجمع البيانات
• 📱 الجلسات - جلسات جاهزة للاستخدام
• ❓ FAQ - الأسئلة الشائعة
• 💬 الدعم - اتصل بنا

اختر القسم الذي تحتاجه على لوحة المفاتيح أدناه 👇""",
        "profile": """👤 <b>المعلومات</b>
├ اسم المستخدم: {username}
├ المعرف: <code>{user_id}</code>
╰ الحسابات المشتراة: <b>{accounts_bought}</b>

🏦 <b>المالية</b>
├ الرصيد: <b>{balance} $</b>
├ عدد الإحالات: <b>{ref_count}</b>
╰ رصيد الإحالة: <b>{ref_balance} $</b>""",
        "wallet": """💳 <b>المحفظة</b>

├ الرصيد: <b>{balance} $</b>
╰ رصيد الإحالة: <b>{ref_balance} $</b>""",
        "stealer": """🔐 <b>Stealer</b>

{description}

💰 <b>السعر:</b> <code>5000$</code>
⏰ <b>الوصول لمدة شهر</b>

<i>[فيديو بوت TikTok]</i>""",
        "sessions": "📱 <b>الجلسات</b>\n\n<i>اختر نوع الجلسة:</i>",
        "faq": "❓ <b>الأسئلة الشائعة</b>\n\n<i>ستكون الأسئلة الشائعة هنا</i>",
        "support": "💬 <b>الدعم</b>\n\n<i>@your_support_username</i>",
        "not_subscribed": "❌ أنت غير مشترك في القناة!\n\nاشترك للمتابعة.",
        "channel_button": "📢 القناة",
        "reviews_button": "⭐ المراجعات",
        "insufficient_balance": "❌ <b>رصيد غير كافٍ!</b>\n\nرصيدك: <b>{balance} $</b>\nالمطلوب: <b>{required} $</b>",
        "deposit": "💳 <b>إيداع الرصيد</b>\n\n<i>اختر طريقة الدفع:</i>",
        "withdraw": "➖ <b>سحب الأموال</b>\n\nالحد الأدنى للسحب: <b>100 $</b>\n\n<i>أدخل المبلغ للسحب:</i>",
        "exchange_ref": "🔄 <b>استبدال رصيد الإحالة</b>\n\nرصيد الإحالة الخاص بك: <b>{ref_balance} $</b>\n\n<i>اختر المبلغ للاستبدال:</i>",
        "exchange_success": "✅ <b>تم الاستبدال بنجاح {amount} $</b>",
        "exchange_error": "❌ <b>خطأ في الاستبدال.</b> تحقق من رصيدك.",
        "referral": """👥 <b>برنامج الإحالة</b>

📊 <b>الإحصائيات:</b>
├ إجمالي الإحالات: <b>{total_refs}</b>
├ الحسابات المشتراة: <b>{bought_count}</b>
├ مبلغ المشتريات: <b>{total_bought} $</b>
├ إجمالي الأرباح: <b>{total_earned} $</b>
╰ الأرباح هذا الشهر: <b>{month_earned} $</b>

🔗 <b>رابط الإحالة الخاص بك:</b>
<code>https://t.me/{bot_username}?start=ref{user_id}</code>""",
        "language_changed": "✅ تم تغيير اللغة إلى {language}",
        "account_bought": "✅ تم شراء الحساب بنجاح!",
        "admin_panel": "🔧 لوحة الإدارة",
        "user_banned": "✅ تم حظر المستخدم",
        "user_unbanned": "✅ تم إلغاء حظر المستخدم",
        "balance_updated": "✅ تم تحديث الرصيد",
        "username_not_set": "غير محدد",
        "payment_kb": "CryptoBot",
        "payment_crypto": "عملة مشفرة",
        "deposit_through": "💳 <b>إيداع عبر {payment_type}</b>\n\n<i>أدخل مبلغ الإيداع:</i>",
        "amount_must_be_positive": "❌ يجب أن يكون المبلغ أكبر من 0",
        "deposit_request_created": "✅ تم إنشاء طلب إيداع بقيمة {amount} $.\nانتظر تأكيد المسؤول.",
        "enter_correct_amount": "❌ أدخل مبلغاً صحيحاً",
        "min_withdrawal": "❌ الحد الأدنى للسحب: 100 $",
        "withdrawal_request_created": "✅ تم إنشاء طلب سحب بقيمة {amount} $.\nانتظر معالجة المسؤول.",
        "no_ref_balance": "❌ ليس لديك رصيد إحالة",
        "enter_exchange_amount": "<b>أدخل المبلغ للاستبدال</b> (حتى <b>{max_amount} $</b>):",
        "enter_amount_range": "❌ <b>أدخل مبلغاً من 0 إلى {max_amount} $</b>",
        "no_sessions_available": "لا توجد جلسات متاحة بعد.",
        "product_not_found": "❌ المنتج غير موجود",
        "main_menu": "القائمة الرئيسية",
        "top_up_balance": "💳 إيداع الرصيد",
        "banned_until": "❌ تم حظرك حتى {ban_until}\nالسبب: {reason}",
        "banned_forever": "❌ تم حظرك إلى الأبد\nالسبب: {reason}",
        "transaction_deposit": "إيداع عبر {payment_type}",
        "transaction_withdrawal": "سحب الأموال",
        "transaction_ref_exchange": "استبدال رصيد الإحالة",
        "transaction_purchase": "شراء {product_name}",
        "transaction_ref_earn": "الإحالة اشترت {product_name}",
        "stealer_description": """Stealer هو أداة قوية لجمع البيانات.
    
الميزات:
• جمع كلمات المرور والملفات التعريفية
• جمع بيانات البطاقات
• جمع محافظ العملات المشفرة
• والمزيد""",
    }
}

def get_text(key: str, language: str = "ru", **kwargs) -> str:
    """Получить переведённый текст"""
    return TRANSLATIONS.get(language, TRANSLATIONS["ru"]).get(key, key).format(**kwargs)

