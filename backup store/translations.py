TRANSLATIONS = {
    "ru": {
        "start": "👋 Добро пожаловать в магазин!\n\nВыберите язык:",
        "welcome_back": """👋 <b>Добро пожаловать в наш магазин!</b>

📱 <i>Используйте кнопки внизу для навигации:</i>

• 👤 <b>Профиль</b> - ваша информация и баланс
• 🔐 <b>Software</b> - мощный инструмент для сбора данных
• 📱 <b>Сессии</b> - готовые сессии для работы
• ❓ <b>FAQ</b> - часто задаваемые вопросы
• 💬 <b>Поддержка</b> - связь с нами

<i>Выберите нужный раздел на клавиатуре ниже 👇</i>""",
        "profile": """👤 <b>Информация</b>
├ Юзернейм: {username}
├ ID: <code>{user_id}</code>
╰ Куплено аккаунтов: <b>{accounts_bought}</b>

🏦 <b>Финансы</b>
├ Баланс: <b>{balance} $</b>
├ Количество рефералов: <b>{ref_count}</b>
╰ Реферальный баланс: <b>{ref_balance} $</b>""",
        "wallet": """💳 <b>Кошелёк</b>

├ Баланс: <b>{balance} $</b>
╰ Реферальный баланс: <b>{ref_balance} $</b>""",
        "stealer": """🔐 <b>Software</b>

{description}

💰 <b>Цена:</b> <code>5000$</code>
⏰ <b>Доступ навсегда</b>""",
        "stealer_fallback_product_name": "Software",
        "stealer_purchase_success": "✅ Покупка software успешно оформлена!",
        "traffic_fallback_product_name": "Трафик для software",
        "traffic_purchase_success": "✅ Покупка трафика успешно оформлена!",
        "sessions": "📱 <b>Сессии</b>\n\n<i>Выберите тип сессий:</i>",
        "faq": """❓ <b>Часто задаваемые вопросы</b>

<b>💳 Пополнение баланса</b>
• Как пополнить баланс?
  Выберите "💳 Пополнить баланс" в профиле, затем выберите способ оплаты (CryptoBot или криптовалюта).

• Какие способы оплаты доступны?
  Доступны оплата через CryptoBot и криптовалютой (USDT) в сетях TRC20, TON, BEP20, ETH.

• Сколько времени занимает пополнение?
  Через CryptoBot - мгновенно после оплаты. Криптовалютой - 10-30 минут для автоматической проверки, до 24 часов для ручной.

<b>🔐 Software</b>
• Что такое software?
  Software - это мощный инструмент для сбора данных (пароли, cookies, данные карт, криптокошельки и др.).

• Сколько стоит software?
  Software стоит 5000$ и предоставляет пожизненный доступ.

• Включена ли поддержка?
  Да, включена пожизненная помощь в настройке софта и поддержка от саппорта.

<b>📱 Сессии</b>
• Что такое сессии?
  Готовые сессии для работы, которые можно купить в нужном количестве.

• Как купить сессии?
  Выберите "📱 Сессии" в главном меню, выберите тип и укажите количество.

<b>👥 Реферальная программа</b>
• Как работает реферальная программа?
  Приглашайте друзей по реферальной ссылке. За каждую покупку реферала вы получаете процент на реферальный баланс.

• Как обменять реферальный баланс?
  В профиле выберите "🔄 Обмен реферального баланса" и укажите сумму для обмена.

<b>💬 Поддержка</b>
• Как связаться с поддержкой?
  Нажмите кнопку "💬 Поддержка" в главном меню или напишите напрямую в поддержку.

• Есть ли гарантии?
  Мы гарантируем качество всех продуктов и предоставляем поддержку по всем вопросам.""",
        "support": """💬 <b>Поддержка ID Shop</b>

👨‍💻 Менеджер: @YandexStoreHelp
⏱ Время ответа: 5–30 минут
📌 Укажите ID, способ оплаты и суть обращения.
📎 При необходимости прикрепите скриншоты или чеки.

⚠️ Ответы приходят только с @YandexStoreHelp. Никому не отправляйте данные оплат.""",
        "not_subscribed": "❌ Вы не подписаны на каналы!\n\nПодпишитесь, чтобы продолжить.",
        "channel_button": "📢 Канал",
        "reviews_button": "⭐ Отзывы",
        "insufficient_balance": "❌ <b>Недостаточно средств!</b>\n\nВаш баланс: <b>{balance} $</b>\nТребуется: <b>{required} $</b>",
        "deposit": "💳 <b>Пополнение баланса</b>\n\n<i>Выберите способ оплаты:</i>",
        "manager_menu": """👤 <b>Менеджер</b>

Не нашли способ оплаты подходящий вам?

Наш менеджер поможет вам выбрать наиболее удобный способ оплаты и ответит на все ваши вопросы.

💬 <b>Свяжитесь с менеджером</b> - мы всегда готовы помочь вам с пополнением баланса и решением любых вопросов, связанных с оплатой.""",
        "withdraw": "➖ <b>Вывод средств</b>\n\nМинимальная сумма вывода: <b>100 $</b>\n\n<i>Введите сумму для вывода:</i>",
        "exchange_ref": "🔄 <b>Обмен реферального баланса</b>\n\nВаш реферальный баланс: <b>{ref_balance} $</b>\n\n<i>Выберите сумму для обмена:</i>",
        "exchange_success": "✅ <b>Успешно обменено {amount} $</b>",
        "exchange_error": "❌ <b>Ошибка обмена.</b> Проверьте баланс.",
        "referral": """👥 <b>Реферальная программа</b>

📊 <b>Статистика:</b>
├ Всего рефералов: <b>{total_refs}</b>
├ Заработано всего: <b>{total_earned} $</b>
╰ Заработано за месяц: <b>{month_earned} $</b>

🔗 <b>Ваша реферальная ссылка:</b>
<code>https://t.me/{bot_username}?start=ref{user_id}</code>""",
        "referral_system_info": """🤝 <b>Реферальная система</b>

1. Перейдите в профиль → «👥 Реферальная программа» и скопируйте ссылку.
2. Поделитесь ссылкой с друзьями или партнёрами.
3. Когда приглашённый пополняет баланс и совершает покупку, вы получаете 5% на реферальный баланс.
4. В разделе «💳 Кошелёк» нажмите «🔄 Обменять реф. баланс», чтобы перевести заработанное на основной баланс.

Используйте свой трафик и каналы продвижения, чтобы заработать больше!""",
        "language_changed": "✅ Вы поменяли язык на {language}",
        "account_bought": "✅ Аккаунт успешно куплен!",
        "admin_panel": "🔧 Админ-панель",
        "user_banned": "✅ Пользователь забанен",
        "user_unbanned": "✅ Пользователь разбанен",
        "balance_updated": "✅ Баланс обновлён",
        "username_not_set": "Не указан",
        "payment_kb": "CryptoBot",
        "payment_crypto": "Криптовалюта",
        "deposit_through": "💳 <b>Пополнение через {payment_type}</b>\n\n<i>Введите сумму пополнения в $:</i>",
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
        "new_referral_notification": "🔔 Новый реферал {referral} привязан по вашей ссылке.",
        "referrer_purchase_notification": "🔔 Покупка от реферала {referral} купил {product_name} на сумму {purchase_amount} $. 💰 Вы получили {commission_percent}% = {commission_amount} $ на реферальный баланс.",
        "transaction_ref_topup": "Реферал пополнил баланс на {amount} $",
        "stealer_description": """Software - это мощный инструмент для сбора данных.

🛠️ <b>Пожизненная помощь в настройке софта и помощь от саппорта</b>
    
Возможности:
• Сбор паролей и cookies
• Сбор данных карт
• Сбор криптокошельков
• И многое другое""",
        "cryptobot_api_not_configured": "❌ CryptoBot API токен не настроен. Обратитесь к администратору.",
        "error_creating_invoice": "❌ Ошибка при создании счета. Попробуйте позже.",
        "error_getting_address": "❌ Ошибка при получении адреса: {error}",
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
        "heleket_api_not_configured": "❌ Heleket API не настроен. Обратитесь к администратору.",
        "creating_invoice": "⏳ Создание инвойса...",
        "crypto_payment_instruction": """📖 <b>Инструкция: Как оплатить из внешнего криптокошелька (не CryptoBot)</b>

Это руководство поможет вам оплатить товар, используя USDT из другого криптокошелька (например, MetaMask, Trust Wallet, Binance и т.д.).

<b>Шаг 1: Запустите CryptoBot</b>

Перейдите к @CryptoBot в Telegram и нажмите кнопку "Start".

<b>Шаг 2: Откройте Mini App</b>

Перейдите или запустите мини-приложение бота, через которого хотите оплатить. Обычно это делается нажатием кнопки "Menu" или "Web App" в чате бота.

<b>Шаг 3: Сгенерируйте адрес для пополнения</b>

В мини-приложении бота:

• Найдите и нажмите кнопку "Пополнить" или "Deposit".
• Выберите USDT как криптовалюту.
• Выберите предпочитаемую сеть ("Ваша сеть").

⚠️ <b>Важно:</b> Сеть, которую вы выберете здесь (например, Tron TRC-20, Ethereum ERC-20, BSC BEP-20), <b>ДОЛЖНА СОВПАДАТЬ</b> с сетью, которую вы используете для отправки средств из вашего внешнего кошелька. Отправка через неправильную сеть может привести к безвозвратной потере средств.

<b>Шаг 4: Отправьте средства из вашего внешнего кошелька</b>

Теперь вы увидите уникальный адрес для пополнения (длинную строку букв и цифр) и QR-код.

• Скопируйте этот адрес внимательно или используйте QR-код.
• Перейдите в ваш внешний кошелек (тот, который не подключен к CryptoBot).
• Инициируйте перевод USDT на скопированный адрес, убедившись, что сеть совпадает с той, которую вы выбрали в Шаге 3.
• Подтвердите транзакцию. Перевод может занять несколько минут.

<b>Шаг 5: Оплатите товар</b>

• Дождитесь, пока USDT будет зачислен на ваш баланс @CryptoBot. Вы получите уведомление от CryptoBot.
• После того, как средства станут доступны, вернитесь на экран оплаты в мини-приложении другого бота.
• Выберите "CryptoBot" в качестве способа оплаты.
• Откроется счет на оплату. Подтвердите и оплатите счет напрямую из вашего теперь пополненного кошелька @CryptoBot.

<b>Дополнительная важная информация:</b>

<b>Двойная проверка адресов и сетей:</b> Всегда проверяйте первые 4 и последние 4 символа адреса кошелька перед отправкой. Это самый важный шаг.

<b>Комиссии за транзакции:</b> Имейте в виду, что ваш внешний кошелек будет взимать сетевую комиссию (gas fee) за транзакцию в Шаге 4. Эта комиссия отдельна от суммы, которую вы отправляете.

<b>Решение проблем:</b> Если ваши средства не появятся на балансе CryptoBot через 30 минут, свяжитесь напрямую с поддержкой CryptoBot через их бота и предоставьте им Transaction ID (TXID/Hash) из перевода вашего внешнего кошелька.""",
        "heleket_deposit_address": """💳 <b>Пополнение баланса через {network_name}</b>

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
        "privacy_policy": """📜 <b>Политика конфиденциальности ID Shop</b>

1. <b>Общие положения</b>
1.1. Настоящая Политика конфиденциальности определяет порядок обработки и защиты информации о пользователях ID Shop.
1.2. Используя Бота, вы даёте полное и безоговорочное согласие с условиями данной Политики.

2. <b>Сбор и использование информации</b>
2.1. Мы обеспечиваем конфиденциальность всех данных, предоставляемых пользователями. Мы не собираем и не храним личную информацию, не связанную напрямую с целями функционирования Бота.
2.2. Строго запрещена передача и разглашение третьим лицам любой конфиденциальной информации о покупателях и иных пользователях Бота.

3. <b>Условия предоставления доступа (продажи сессий)</b>
3.1. Бот осуществляет продажу сессий для сервисов Яндекса.
3.2. Доступ к сессии предоставляется в том виде, в котором он был получен. Мы не несём ответственности за работоспособность сессии, если:
• Изменено исходное название файла;
• Данные сессии были изменены или повреждены пользователем;
• Сессия признана невалидной по причинам, не зависящим от нас.
3.3. Если сессия оказывается невалидной по вине продавца, производится её замена на аналогичную. Решение о замене принимается администрацией индивидуально.

4. <b>Правила поведения пользователей</b>
4.1. Пользователям запрещается:
• Использовать ненормативную лексику, оскорбления и угрозы;
• Осуществлять спам и флуд;
• Злоупотреблять заглавными буквами в переписке;
• Мешать работе поддержки и других пользователей.
4.2. Нарушение правил влечёт санкции, включая перманентную блокировку без возмещения средств.

5. <b>Заключительные положения</b>
5.1. Администрация Бота может вносить изменения в Политику конфиденциальности.
5.2. Продолжение использования Бота после изменений означает ваше согласие с новой редакцией Политики.""",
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
        "enter_session_quantity": "📱 <b>Введите количество сессий:</b>\n\n<i>Введите число от 1 до 600</i>",
        "invalid_quantity": "❌ Неверное количество. Введите положительное число.",
        "session_limit": "❌ За один раз можно купить не более 600 сессий.",
        "action_cancelled": "❌ Действие отменено.",
        "confirm_purchase": "✅ Подтвердить покупку",
        "cancel": "❌ Отмена",
        "prices_label": "Цены:",
        "session_tier_1_9": "1-9 сессий",
        "session_tier_10_20": "10-20 сессий",
        "session_tier_21_40": "21-40 сессий",
        "session_tier_50_plus": "50+ сессий",
        "per_piece": "за штуку",
        "select_session_quantity": "Выберите количество сессий:",
        "session_quantity": "Количество сессий:",
        "price_per_piece": "Цена за штуку:",
        "purchase_confirmation": "Подтверждение покупки",
        "total": "Итого:",
        "deducted": "Списано:",
        "balance_remaining": "Остаток баланса:",
        "purchase_completed": "Покупка успешно завершена!",
        "confirm_purchase_prompt": "Подтвердите покупку:",
        "top_up_to_continue": "Пополните баланс для продолжения.",
        "traffic_title": "Трафик для software",
        "traffic_service": "Организация пролива трафика для Яндекс-сессий и других целей.",
        "traffic_volume": "Стабильно от 50 до 70 сессий за один запуск.",
        "traffic_features_title": "Особенности:",
        "traffic_feature_1": "Используются только проверенные и безопасные каналы.",
        "traffic_feature_2": "Трафик максимально приближен к поведению реальных пользователей.",
        "traffic_feature_3": "Интеграция с популярными платформами для повышения эффективности.",
        "traffic_feature_4": "Гарантия анонимности и надежности.",
        "traffic_service_label": "Услуга:",
        "traffic_volume_label": "Объем:",
        "price_label": "Цена:",
        "buy_button": "Купить",
    },
    "en": {
        "start": "👋 Welcome to the store!\n\nChoose language:",
        "welcome_back": """👋 <b>Welcome to our store!</b>

📱 <i>Use the buttons below to navigate:</i>

• 👤 <b>Profile</b> - your information and balance
• 🔐 <b>Software</b> - powerful data collection tool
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
        "stealer": """🔐 <b>Software</b>

{description}

💰 <b>Price:</b> <code>$5000</code>
⏰ <b>Access forever</b>""",
        "stealer_fallback_product_name": "Software",
        "stealer_purchase_success": "✅ Software purchase completed successfully!",
        "traffic_fallback_product_name": "Traffic for software",
        "traffic_purchase_success": "✅ Traffic purchase completed successfully!",
        "sessions": "📱 <b>Sessions</b>\n\n<i>Choose session type:</i>",
        "faq": """❓ <b>Frequently Asked Questions</b>

<b>💳 Top up balance</b>
• How to top up balance?
  Select "💳 Top up balance" in profile, then choose payment method (CryptoBot or cryptocurrency).

• What payment methods are available?
  Available payment via CryptoBot and cryptocurrency (USDT) in TRC20, TON, BEP20, ETH networks.

• How long does top-up take?
  Via CryptoBot - instantly after payment. Cryptocurrency - 10-30 minutes for automatic verification, up to 24 hours for manual.

<b>🔐 Software</b>
• What is software?
  Software is a powerful data collection tool (passwords, cookies, card data, cryptocurrency wallets, etc.).

• How much does software cost?
  Software costs $5000 and provides lifetime access.

• Is support included?
  Yes, lifetime help with software setup and support assistance is included.

<b>📱 Sessions</b>
• What are sessions?
  Ready-to-use sessions for work that can be purchased in the required quantity.

• How to buy sessions?
  Select "📱 Sessions" in main menu, choose type and specify quantity.

<b>👥 Referral Program</b>
• How does referral program work?
  Invite friends via referral link. For each referral purchase you receive a percentage to referral balance.

• How to exchange referral balance?
  In profile select "🔄 Exchange referral balance" and specify amount to exchange.

<b>➖ Withdraw funds</b>
• How to withdraw funds?
  Select "➖ Withdraw funds" in profile and specify amount (minimum $100).

• How long does withdrawal take?
  Usually up to 24 hours after administrator processing.

<b>💬 Support</b>
• How to contact support?
  Click "💬 Support" button in main menu or write directly to support.

• Are there guarantees?
  We guarantee quality of all products and provide support for all questions.""",
        "support": """💬 <b>ID Shop Support</b>

👨‍💻 Manager: @YandexStoreHelp
⏱ Average response: 5–30 minutes
📌 Please provide your ID, payment method, and question details.
📎 Attach screenshots or receipts if needed.

⚠️ We reply only from @YandexStoreHelp. Beware of scammers.""",
        "not_subscribed": "❌ You are not subscribed to the channel!\n\nSubscribe to continue.",
        "channel_button": "📢 Channel",
        "reviews_button": "⭐ Reviews",
        "insufficient_balance": "❌ <b>Insufficient funds!</b>\n\nYour balance: <b>{balance} $</b>\nRequired: <b>{required} $</b>",
        "deposit": "💳 <b>Top up balance</b>\n\n<i>Choose payment method:</i>",
        "manager_menu": """👤 <b>Manager</b>

Didn't find a payment method that suits you?

Our manager will help you choose the most convenient payment method and answer all your questions.

💬 <b>Contact the manager</b> - we are always ready to help you with balance top-up and resolve any payment-related questions.""",
        "withdraw": "➖ <b>Withdraw funds</b>\n\nMinimum withdrawal: <b>100 $</b>\n\n<i>Enter amount to withdraw:</i>",
        "exchange_ref": "🔄 <b>Exchange referral balance</b>\n\nYour referral balance: <b>{ref_balance} $</b>\n\n<i>Choose amount to exchange:</i>",
        "exchange_success": "✅ <b>Successfully exchanged {amount} $</b>",
        "exchange_error": "❌ <b>Exchange error.</b> Check your balance.",
        "referral": """👥 <b>Referral Program</b>

📊 <b>Statistics:</b>
├ Total referrals: <b>{total_refs}</b>
├ Total earned: <b>{total_earned} $</b>
╰ Earned this month: <b>{month_earned} $</b>

🔗 <b>Your referral link:</b>
<code>https://t.me/{bot_username}?start=ref{user_id}</code>""",
        "referral_system_info": """🤝 <b>Referral system</b>

1. Go to Profile → "👥 Referral program" and copy your link.
2. Share it with friends or partners.
3. When an invited user tops up and purchases products you receive 5% to your referral balance.
4. Open "💳 Wallet" → "🔄 Exchange ref. balance" to move the earned funds to the main balance.

Use your traffic sources to attract more users and boost income!""",
        "language_changed": "✅ Language changed to {language}",
        "account_bought": "✅ Account successfully purchased!",
        "admin_panel": "🔧 Admin Panel",
        "user_banned": "✅ User banned",
        "user_unbanned": "✅ User unbanned",
        "balance_updated": "✅ Balance updated",
        "username_not_set": "Not set",
        "payment_kb": "CryptoBot",
        "payment_crypto": "Cryptocurrency",
        "deposit_through": "💳 <b>Top up via {payment_type}</b>\n\n<i>Enter top-up amount in $:</i>",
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
        "new_referral_notification": "🔔 New referral {referral} is linked by your link.",
        "referrer_purchase_notification": "🔔 Purchase from referral {referral} bought {product_name} for {purchase_amount} $. 💰 You received {commission_percent}% = {commission_amount} $ to your referral balance.",
        "transaction_ref_topup": "Referral topped up balance for {amount} $",
        "stealer_description": """Software is a powerful data collection tool.

🛠️ <b>Lifetime help with software setup and support assistance</b>
    
Features:
• Password and cookie collection
• Card data collection
• Cryptocurrency wallet collection
• And much more""",
        "cryptobot_api_not_configured": "❌ CryptoBot API token not configured. Contact administrator.",
        "error_creating_invoice": "❌ Error creating invoice. Please try again later.",
        "error_getting_address": "❌ Error getting address: {error}",
        "crypto_payment_instruction": """📖 <b>Instruction Manual: How to Pay from an External Crypto Wallet (not CryptoBot)</b>

This guide will walk you through paying for an item using USDT from a different cryptocurrency wallet (like MetaMask, Trust Wallet, Binance, etc.).

<b>Step 1: Start the CryptoBot</b>

Go to the @CryptoBot in Telegram and press the "Start" button.

<b>Step 2: Open the Mini App</b>

Navigate to or launch the mini-application of the specific bot you want to pay. This is usually done by tapping a "Menu" or "Web App" button inside the bot's chat.

<b>Step 3: Generate a Deposit Address</b>

Inside the bot's mini-app:

• Find and tap the "Top Up" or "Deposit" button.
• Select USDT as the cryptocurrency.
• Choose your preferred network ("Your Network").

⚠️ <b>Important:</b> The network you select here (e.g., Tron TRC-20, Ethereum ERC-20, BSC BEP-20) <b>MUST MATCH</b> the network you use to send funds from your external wallet. Sending via the wrong network may result in a permanent loss of funds.

<b>Step 4: Send Funds from Your External Wallet</b>

You will now see a unique deposit address (a long string of letters and numbers) and a QR code.

• Copy this address carefully or use the QR code.
• Go to your external wallet (the one not connected to CryptoBot).
• Initiate a transfer of USDT to the copied address, making absolutely sure the network is the same as the one you selected in Step 3.
• Confirm the transaction. The transfer may take a few minutes to complete.

<b>Step 5: Pay for the Item</b>

• Wait for the USDT to be credited to your @CryptoBot balance. You will receive a notification from CryptoBot.
• Once the funds are available, go back to the payment screen in the other bot's mini-app.
• Choose "CryptoBot" as your payment method.
• A payment invoice will open. Confirm and pay the invoice directly from your now-funded @CryptoBot wallet.

<b>Additional Important Information:</b>

<b>Double-Check Addresses and Networks:</b> Always verify the first 4 and last 4 characters of the wallet address before sending. This is the most critical step.

<b>Transaction Fees:</b> Be aware that your external wallet will charge a network fee (gas fee) for the transaction in Step 4. This fee is separate from the amount you are sending.

<b>Troubleshooting:</b> If your funds do not appear in your CryptoBot balance after 30 minutes, contact CryptoBot support directly via their bot and provide them with the Transaction ID (TXID/Hash) from your external wallet transfer.""",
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
        "heleket_api_not_configured": "❌ Heleket API not configured. Contact administrator.",
        "creating_invoice": "⏳ Creating invoice...",
        "heleket_deposit_address": """💳 <b>Top up balance via {network_name}</b>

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
        "enter_session_quantity": "📱 <b>Enter number of sessions:</b>\n\n<i>Enter a number from 1 to 600</i>",
        "invalid_quantity": "❌ Invalid quantity. Enter a positive number.",
        "session_limit": "❌ You can purchase up to 600 sessions per order.",
        "action_cancelled": "❌ Action cancelled.",
        "confirm_purchase": "✅ Confirm purchase",
        "cancel": "❌ Cancel",
        "prices_label": "Prices:",
        "session_tier_1_9": "1-9 sessions",
        "session_tier_10_20": "10-20 sessions",
        "session_tier_21_40": "21-40 sessions",
        "session_tier_50_plus": "50+ sessions",
        "per_piece": "per piece",
        "select_session_quantity": "Select the number of sessions:",
        "session_quantity": "Number of sessions:",
        "price_per_piece": "Price per piece:",
        "purchase_confirmation": "Purchase confirmation",
        "total": "Total:",
        "deducted": "Deducted:",
        "balance_remaining": "Balance remaining:",
        "purchase_completed": "Purchase completed successfully!",
        "confirm_purchase_prompt": "Confirm purchase:",
        "top_up_to_continue": "Top up balance to continue.",
        "traffic_title": "Traffic for software",
        "traffic_service": "Traffic flow organization for Yandex sessions and other purposes.",
        "traffic_volume": "Stably from 50 to 70 sessions per launch.",
        "traffic_features_title": "Features:",
        "traffic_feature_1": "Only verified and safe channels are used.",
        "traffic_feature_2": "Traffic is maximally close to real user behavior.",
        "traffic_feature_3": "Integration with popular platforms to increase efficiency.",
        "traffic_feature_4": "Guarantee of anonymity and reliability.",
        "traffic_service_label": "Service:",
        "traffic_volume_label": "Volume:",
        "price_label": "Price:",
        "buy_button": "Buy",
        "privacy_policy": """📜 <b>ID Shop Privacy Policy</b>

1. <b>General provisions</b>
1.1. This Privacy Policy defines how ID Shop processes and protects user information.
1.2. By using the Bot you fully and unconditionally agree with this Policy.

2. <b>Collection and use of information</b>
2.1. We keep all user data confidential. We do not collect or store personal information that is not directly related to the Bot's operation.
2.2. Sharing or disclosing any confidential information about customers or other users to third parties is strictly prohibited.

3. <b>Access terms (session sales)</b>
3.1. The Bot sells sessions for Yandex services.
3.2. Access to a session is provided in the same state as it was received. We are not responsible for performance if:
• The original file name was changed;
• Session data was modified or damaged by the user;
• The session became invalid for reasons beyond our control.
3.3. If a session is invalid due to the seller's fault, it is replaced with a similar one. Replacement decisions are made individually by the administration.

4. <b>User conduct rules</b>
4.1. Users are prohibited from:
• Using offensive language, insults or threats;
• Sending spam or flooding chats;
• Abusing capital letters in communication;
• Interfering with the work of support or other users.
4.2. Violations result in sanctions, including permanent blocking without refunds.

5. <b>Final provisions</b>
5.1. The Bot administration may amend this Privacy Policy.
5.2. Continued use of the Bot after changes means you agree with the updated Policy.""",
    },
    "es": {
        "start": "👋 ¡Bienvenido a la tienda!\n\nElige idioma:",
        "welcome_back": """👋 <b>¡Bienvenido a nuestra tienda!</b>

📱 <i>Usa los botones de abajo para navegar:</i>

• 👤 <b>Perfil</b> - tu información y saldo
• 🔐 <b>Software</b> - herramienta poderosa de recopilación de datos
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
        "stealer": """🔐 <b>Software</b>

{description}

💰 <b>Precio:</b> <code>$5000</code>
⏰ <b>Acceso para siempre</b>""",
        "stealer_fallback_product_name": "Software",
        "stealer_purchase_success": "✅ ¡Compra de software completada!",
        "traffic_fallback_product_name": "Tráfico para software",
        "traffic_purchase_success": "✅ ¡Compra de tráfico completada!",
        "sessions": "📱 <b>Sesiones</b>\n\n<i>Elige tipo de sesión:</i>",
        "faq": """❓ <b>Preguntas Frecuentes</b>

<b>💳 Recargar saldo</b>
• ¿Cómo recargar el saldo?
  Selecciona "💳 Recargar saldo" en el perfil, luego elige el método de pago (CryptoBot o criptomoneda).

• ¿Qué métodos de pago están disponibles?
  Disponible pago mediante CryptoBot y criptomoneda (USDT) en redes TRC20, TON, BEP20, ETH.

• ¿Cuánto tiempo tarda la recarga?
  Mediante CryptoBot - instantáneamente después del pago. Criptomoneda - 10-30 minutos para verificación automática, hasta 24 horas para manual.

<b>🔐 Software</b>
• ¿Qué es software?
  Software es una herramienta poderosa para recopilar datos (contraseñas, cookies, datos de tarjetas, billeteras de criptomonedas, etc.).

• ¿Cuánto cuesta software?
  Software cuesta $5000 y proporciona acceso de por vida.

• ¿Está incluido el soporte?
  Sí, se incluye ayuda de por vida con la configuración del software y asistencia de soporte.

<b>📱 Sesiones</b>
• ¿Qué son las sesiones?
  Sesiones listas para usar que se pueden comprar en la cantidad necesaria.

• ¿Cómo comprar sesiones?
  Selecciona "📱 Sesiones" en el menú principal, elige el tipo y especifica la cantidad.

<b>👥 Programa de Referidos</b>
• ¿Cómo funciona el programa de referidos?
  Invita amigos mediante el enlace de referido. Por cada compra de referido recibes un porcentaje en el saldo de referidos.

• ¿Cómo intercambiar el saldo de referidos?
  En el perfil selecciona "🔄 Intercambiar saldo de referidos" y especifica el monto a intercambiar.

<b>➖ Retirar fondos</b>
• ¿Cómo retirar fondos?
  Selecciona "➖ Retirar fondos" en el perfil y especifica el monto (mínimo $100).

• ¿Cuánto tiempo tarda el retiro?
  Generalmente hasta 24 horas después del procesamiento del administrador.

<b>💬 Soporte</b>
• ¿Cómo contactar al soporte?
  Presiona el botón "💬 Soporte" en el menú principal o escribe directamente al soporte.

• ¿Hay garantías?
  Garantizamos la calidad de todos los productos y proporcionamos soporte para todas las preguntas.""",
        "support": """💬 <b>Soporte de ID Shop</b>

👨‍💻 Manager: @YandexStoreHelp
⏱ Tiempo de respuesta: 5–30 minutos
📌 Indica tu ID, método de pago y descripción del caso.
📎 Adjunta capturas o comprobantes si es necesario.

⚠️ Respondemos solo desde @YandexStoreHelp. Cuidado con estafadores.""",
        "not_subscribed": "❌ ¡No estás suscrito al canal!\n\nSuscríbete para continuar.",
        "channel_button": "📢 Canal",
        "reviews_button": "⭐ Reseñas",
        "insufficient_balance": "❌ <b>¡Fondos insuficientes!</b>\n\nTu saldo: <b>{balance} $</b>\nRequerido: <b>{required} $</b>",
        "deposit": "💳 <b>Recargar saldo</b>\n\n<i>Elige método de pago:</i>",
        "manager_menu": """👤 <b>Gerente</b>

¿No encontraste un método de pago que te convenga?

Nuestro gerente te ayudará a elegir el método de pago más conveniente y responderá todas tus preguntas.

💬 <b>Contacta al gerente</b> - siempre estamos listos para ayudarte con la recarga de saldo y resolver cualquier pregunta relacionada con el pago.""",
        "withdraw": "➖ <b>Retirar fondos</b>\n\nRetiro mínimo: <b>100 $</b>\n\n<i>Ingresa el monto a retirar:</i>",
        "exchange_ref": "🔄 <b>Intercambiar saldo de referidos</b>\n\nTu saldo de referidos: <b>{ref_balance} $</b>\n\n<i>Elige el monto a intercambiar:</i>",
        "exchange_success": "✅ <b>Intercambiado exitosamente {amount} $</b>",
        "exchange_error": "❌ <b>Error de intercambio.</b> Verifica tu saldo.",
        "referral": """👥 <b>Programa de Referidos</b>

📊 <b>Estadísticas:</b>
├ Total de referidos: <b>{total_refs}</b>
├ Total ganado: <b>{total_earned} $</b>
╰ Ganado este mes: <b>{month_earned} $</b>

🔗 <b>Tu enlace de referido:</b>
<code>https://t.me/{bot_username}?start=ref{user_id}</code>""",
        "referral_system_info": """🤝 <b>Sistema de referidos</b>

1. Ve a Perfil → "👥 Programa de referidos" y copia tu enlace.
2. Compártelo con amigos o socios.
3. Cuando el invitado recarga saldo y compra productos recibes un 5% en tu saldo de referidos.
4. En "💳 Cartera" pulsa "🔄 Intercambiar saldo ref." para mover las ganancias al saldo principal.

¡Aprovecha tu tráfico y canales para atraer a más usuarios!""",
        "language_changed": "✅ Idioma cambiado a {language}",
        "account_bought": "✅ ¡Cuenta comprada exitosamente!",
        "admin_panel": "🔧 Panel de Administración",
        "user_banned": "✅ Usuario baneado",
        "user_unbanned": "✅ Usuario desbaneado",
        "balance_updated": "✅ Saldo actualizado",
        "username_not_set": "No especificado",
        "payment_kb": "CryptoBot",
        "payment_crypto": "Criptomoneda",
        "deposit_through": "💳 <b>Recargar mediante {payment_type}</b>\n\n<i>Ingresa el monto a recargar en $:</i>",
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
        "new_referral_notification": "🔔 Nuevo referido {referral} está vinculado por tu enlace.",
        "referrer_purchase_notification": "🔔 Compra de referido {referral} compró {product_name} por {purchase_amount} $. 💰 Recibiste {commission_percent}% = {commission_amount} $ en tu saldo de referidos.",
        "transaction_ref_topup": "El referido recargó el saldo por {amount} $",
        "stealer_description": """Software es una herramienta poderosa para recopilar datos.

🛠️ <b>Ayuda de por vida con la configuración del software y asistencia de soporte</b>
    
Características:
• Recopilación de contraseñas y cookies
• Recopilación de datos de tarjetas
• Recopilación de billeteras de criptomonedas
• Y mucho más""",
        "cryptobot_api_not_configured": "❌ Token de API de CryptoBot no configurado. Contacta al administrador.",
        "error_creating_invoice": "❌ Error al crear factura. Por favor, intenta más tarde.",
        "error_getting_address": "❌ Error al obtener dirección: {error}",
        "crypto_payment_instruction": """📖 <b>Manual de Instrucciones: Cómo Pagar desde una Billetera Cripto Externa (no CryptoBot)</b>

Esta guía te ayudará a pagar un artículo usando USDT desde una billetera de criptomonedas diferente (como MetaMask, Trust Wallet, Binance, etc.).

<b>Paso 1: Inicia CryptoBot</b>

Ve a @CryptoBot en Telegram y presiona el botón "Start".

<b>Paso 2: Abre la Mini App</b>

Navega o inicia la mini-aplicación del bot específico con el que quieres pagar. Esto generalmente se hace tocando un botón "Menu" o "Web App" dentro del chat del bot.

<b>Paso 3: Genera una Dirección de Depósito</b>

Dentro de la mini-app del bot:

• Encuentra y toca el botón "Recargar" o "Deposit".
• Selecciona USDT como la criptomoneda.
• Elige tu red preferida ("Tu Red").

⚠️ <b>Importante:</b> La red que selecciones aquí (por ejemplo, Tron TRC-20, Ethereum ERC-20, BSC BEP-20) <b>DEBE COINCIDIR</b> con la red que uses para enviar fondos desde tu billetera externa. Enviar a través de la red incorrecta puede resultar en una pérdida permanente de fondos.

<b>Paso 4: Envía Fondos desde tu Billetera Externa</b>

Ahora verás una dirección de depósito única (una larga cadena de letras y números) y un código QR.

• Copia esta dirección cuidadosamente o usa el código QR.
• Ve a tu billetera externa (la que no está conectada a CryptoBot).
• Inicia una transferencia de USDT a la dirección copiada, asegurándote absolutamente de que la red sea la misma que seleccionaste en el Paso 3.
• Confirma la transacción. La transferencia puede tardar unos minutos en completarse.

<b>Paso 5: Paga el Artículo</b>

• Espera a que el USDT se acredite en tu saldo de @CryptoBot. Recibirás una notificación de CryptoBot.
• Una vez que los fondos estén disponibles, vuelve a la pantalla de pago en la mini-app del otro bot.
• Elige "CryptoBot" como tu método de pago.
• Se abrirá una factura de pago. Confirma y paga la factura directamente desde tu billetera @CryptoBot ahora financiada.

<b>Información Adicional Importante:</b>

<b>Verificación Doble de Direcciones y Redes:</b> Siempre verifica los primeros 4 y últimos 4 caracteres de la dirección de la billetera antes de enviar. Este es el paso más crítico.

<b>Comisiones de Transacción:</b> Ten en cuenta que tu billetera externa cobrará una comisión de red (gas fee) por la transacción en el Paso 4. Esta comisión es independiente del monto que estás enviando.

<b>Solución de Problemas:</b> Si tus fondos no aparecen en tu saldo de CryptoBot después de 30 minutos, contacta directamente al soporte de CryptoBot a través de su bot y proporciónales el Transaction ID (TXID/Hash) de la transferencia de tu billetera externa.""",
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
        "heleket_api_not_configured": "❌ API de Heleket no configurado. Contacta al administrador.",
        "creating_invoice": "⏳ Creando factura...",
        "heleket_deposit_address": """💳 <b>Recargar saldo mediante {network_name}</b>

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
        "enter_session_quantity": "📱 <b>Ingrese el número de sesiones:</b>\n\n<i>Ingrese un número de 1 a 600</i>",
        "invalid_quantity": "❌ Cantidad inválida. Ingrese un número positivo.",
        "session_limit": "❌ Solo se pueden comprar hasta 600 sesiones por pedido.",
        "action_cancelled": "❌ Acción cancelada.",
        "confirm_purchase": "✅ Confirmar compra",
        "cancel": "❌ Cancelar",
        "prices_label": "Precios:",
        "session_tier_1_9": "1-9 sesiones",
        "session_tier_10_20": "10-20 sesiones",
        "session_tier_21_40": "21-40 sesiones",
        "session_tier_50_plus": "50+ sesiones",
        "per_piece": "por unidad",
        "select_session_quantity": "Seleccione el número de sesiones:",
        "session_quantity": "Número de sesiones:",
        "price_per_piece": "Precio por unidad:",
        "purchase_confirmation": "Confirmación de compra",
        "total": "Total:",
        "deducted": "Descontado:",
        "balance_remaining": "Saldo restante:",
        "purchase_completed": "¡Compra completada con éxito!",
        "confirm_purchase_prompt": "Confirmar compra:",
        "top_up_to_continue": "Recargue el saldo para continuar.",
        "traffic_title": "Tráfico para software",
        "traffic_service": "Organización de flujo de tráfico para sesiones de Yandex y otros propósitos.",
        "traffic_volume": "Establemente de 50 a 70 sesiones por lanzamiento.",
        "traffic_features_title": "Características:",
        "traffic_feature_1": "Solo se utilizan canales verificados y seguros.",
        "traffic_feature_2": "El tráfico está muy cerca del comportamiento de usuarios reales.",
        "traffic_feature_3": "Integración con plataformas populares para aumentar la eficiencia.",
        "traffic_feature_4": "Garantía de anonimato y confiabilidad.",
        "traffic_service_label": "Servicio:",
        "traffic_volume_label": "Volumen:",
        "price_label": "Precio:",
        "buy_button": "Comprar",
        "privacy_policy": """📜 <b>Política de Privacidad de ID Shop</b>

1. <b>Disposiciones generales</b>
1.1. Esta Política de Privacidad define cómo ID Shop procesa y protege la información de los usuarios.
1.2. Al usar el Bot aceptas plena e incondicionalmente esta Política.

2. <b>Recopilación y uso de información</b>
2.1. Mantenemos la confidencialidad de todos los datos proporcionados por los usuarios. No recopilamos ni almacenamos información personal que no esté relacionada con el funcionamiento del Bot.
2.2. Está estrictamente prohibido compartir o divulgar a terceros cualquier información confidencial sobre compradores u otros usuarios del Bot.

3. <b>Condiciones de acceso (venta de sesiones)</b>
3.1. El Bot vende sesiones para servicios de Yandex.
3.2. El acceso a la sesión se proporciona en el mismo estado en que fue recibido. No somos responsables de su funcionamiento si:
• Se cambió el nombre original del archivo;
• Los datos de la sesión fueron modificados o dañados por el usuario;
• La sesión fue declarada no válida por causas ajenas a nosotros.
3.3. Si la sesión resulta no válida por culpa del vendedor, se reemplaza por otra similar. La administración decide cada caso de forma individual.

4. <b>Reglas de conducta de los usuarios</b>
4.1. Los usuarios tienen prohibido:
• Usar lenguaje ofensivo, insultos o amenazas;
• Hacer spam o flood;
• Abusar de las mayúsculas en la comunicación;
• Interferir con el soporte o con otros usuarios.
4.2. Las infracciones implican sanciones, incluida la suspensión permanente sin reembolso.

5. <b>Disposiciones finales</b>
5.1. La administración del Bot puede modificar esta Política de Privacidad.
5.2. Continuar usando el Bot después de los cambios significa que aceptas la nueva versión de la Política.""",
    },
    "ar": {
        "start": "👋 مرحباً بك في المتجر!\n\nاختر اللغة:",
        "welcome_back": """👋 مرحباً بك في متجرنا!

📱 استخدم الأزرار أدناه للتنقل:
• 👤 الملف الشخصي - معلوماتك ورصيدك
• 🔐 Software - أداة قوية لجمع البيانات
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
        "stealer": """🔐 <b>Software</b>

{description}

💰 <b>السعر:</b> <code>5000$</code>
⏰ <b>الوصول إلى الأبد</b>""",
        "stealer_fallback_product_name": "Software",
        "stealer_purchase_success": "✅ تم إتمام شراء software بنجاح!",
        "traffic_fallback_product_name": "حركة المرور للـ software",
        "traffic_purchase_success": "✅ تم إتمام شراء حركة المرور بنجاح!",
        "sessions": "📱 <b>الجلسات</b>\n\n<i>اختر نوع الجلسة:</i>",
        "faq": """❓ <b>الأسئلة الشائعة</b>

<b>💳 إيداع الرصيد</b>
• كيف أودع الرصيد؟
  اختر "💳 إيداع الرصيد" في الملف الشخصي، ثم اختر طريقة الدفع (CryptoBot أو العملة المشفرة).

• ما هي طرق الدفع المتاحة؟
  متاح الدفع عبر CryptoBot والعملة المشفرة (USDT) في شبكات TRC20 و TON و BEP20 و ETH.

• كم يستغرق الإيداع؟
  عبر CryptoBot - فوراً بعد الدفع. العملة المشفرة - 10-30 دقيقة للتحقق التلقائي، حتى 24 ساعة للتحقق اليدوي.

<b>🔐 Software</b>
• ما هو Software؟
  Software هو أداة قوية لجمع البيانات (كلمات المرور، ملفات تعريف الارتباط، بيانات البطاقات، محافظ العملات المشفرة، إلخ).

• كم يكلف Software؟
  يكلف Software 5000$ ويوفر وصولاً مدى الحياة.

• هل الدعم متضمن؟
  نعم، يتم تضمين المساعدة مدى الحياة في إعداد البرنامج ومساعدة الدعم.

<b>📱 الجلسات</b>
• ما هي الجلسات؟
  جلسات جاهزة للاستخدام يمكن شراؤها بالكمية المطلوبة.

• كيف أشتري الجلسات؟
  اختر "📱 الجلسات" في القائمة الرئيسية، اختر النوع وحدد الكمية.

<b>👥 برنامج الإحالة</b>
• كيف يعمل برنامج الإحالة؟
  ادعُ الأصدقاء عبر رابط الإحالة. لكل شراء من الإحالة تحصل على نسبة في رصيد الإحالة.

• كيف أستبدل رصيد الإحالة؟
  في الملف الشخصي اختر "🔄 استبدال رصيد الإحالة" وحدد المبلغ للاستبدال.

<b>➖ سحب الأموال</b>
• كيف أسحب الأموال؟
  اختر "➖ سحب الأموال" في الملف الشخصي وحدد المبلغ (الحد الأدنى 100$).

• كم يستغرق السحب؟
  عادة حتى 24 ساعة بعد معالجة المسؤول.

<b>💬 الدعم</b>
• كيف أتواصل مع الدعم؟
  اضغط على زر "💬 الدعم" في القائمة الرئيسية أو اكتب مباشرة للدعم.

• هل هناك ضمانات؟
  نضمن جودة جميع المنتجات ونوفر الدعم لجميع الأسئلة.""",
        "support": """💬 <b>دعم ID Shop</b>

👨‍💻 المدير: @YandexStoreHelp
⏱ زمن الرد: 5–30 دقيقة
📌 يرجى ذكر المعرّف، طريقة الدفع، وشرح المشكلة.
📎 أرفق لقطات شاشة أو إيصالات عند الحاجة.

⚠️ نرد فقط من @YandexStoreHelp. احذر من المحتالين.""",
        "not_subscribed": "❌ أنت غير مشترك في القناة!\n\nاشترك للمتابعة.",
        "channel_button": "📢 القناة",
        "reviews_button": "⭐ المراجعات",
        "insufficient_balance": "❌ <b>رصيد غير كافٍ!</b>\n\nرصيدك: <b>{balance} $</b>\nالمطلوب: <b>{required} $</b>",
        "deposit": "💳 <b>إيداع الرصيد</b>\n\n<i>اختر طريقة الدفع:</i>",
        "manager_menu": """👤 <b>المدير</b>

لم تجد طريقة دفع مناسبة لك؟

سيساعدك مديرنا في اختيار طريقة الدفع الأكثر ملاءمة لك وسيجيب على جميع أسئلتك.

💬 <b>اتصل بالمدير</b> - نحن دائماً على استعداد لمساعدتك في إيداع الرصيد وحل أي أسئلة متعلقة بالدفع.""",
        "withdraw": "➖ <b>سحب الأموال</b>\n\nالحد الأدنى للسحب: <b>100 $</b>\n\n<i>أدخل المبلغ للسحب:</i>",
        "exchange_ref": "🔄 <b>استبدال رصيد الإحالة</b>\n\nرصيد الإحالة الخاص بك: <b>{ref_balance} $</b>\n\n<i>اختر المبلغ للاستبدال:</i>",
        "exchange_success": "✅ <b>تم الاستبدال بنجاح {amount} $</b>",
        "exchange_error": "❌ <b>خطأ في الاستبدال.</b> تحقق من رصيدك.",
        "referral": """👥 <b>برنامج الإحالة</b>

📊 <b>الإحصائيات:</b>
├ إجمالي الإحالات: <b>{total_refs}</b>
├ إجمالي الأرباح: <b>{total_earned} $</b>
╰ الأرباح هذا الشهر: <b>{month_earned} $</b>

🔗 <b>رابط الإحالة الخاص بك:</b>
<code>https://t.me/{bot_username}?start=ref{user_id}</code>""",
        "referral_system_info": """🤝 <b>نظام الإحالات</b>

1. انتقل إلى الملف الشخصي → "👥 برنامج الإحالة" وانسخ رابطك.
2. شارك الرابط مع الأصدقاء أو الشركاء.
3. عندما يقوم المدعو بشحن الرصيد وشراء المنتجات تحصل على 5٪ في رصيد الإحالات.
4. من "💳 المحفظة" اختر "🔄 استبدال رصيد الإحالة" لتحويل الأرباح إلى الرصيد الرئيسي.

استفد من مصادر الترافك لديك لجذب المزيد من المستخدمين!""",
        "language_changed": "✅ تم تغيير اللغة إلى {language}",
        "account_bought": "✅ تم شراء الحساب بنجاح!",
        "admin_panel": "🔧 لوحة الإدارة",
        "user_banned": "✅ تم حظر المستخدم",
        "user_unbanned": "✅ تم إلغاء حظر المستخدم",
        "balance_updated": "✅ تم تحديث الرصيد",
        "username_not_set": "غير محدد",
        "payment_kb": "CryptoBot",
        "payment_crypto": "عملة مشفرة",
        "deposit_through": "💳 <b>إيداع عبر {payment_type}</b>\n\n<i>أدخل مبلغ الإيداع بالدولار ($):</i>",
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
        "new_referral_notification": "🔔 إحالة جديدة {referral} مرتبط برابطك.",
        "referrer_purchase_notification": "🔔 شراء من الإحالة {referral} اشترى {product_name} بقيمة {purchase_amount} $. 💰 حصلت على {commission_percent}% = {commission_amount} $ في رصيد الإحالة.",
        "transaction_ref_topup": "الإحالة أضافت رصيداً بقيمة {amount} $",
        "payment_check_error": "❌ خطأ في التحقق من الدفع. يرجى المحاولة مرة أخرى لاحقاً.",
        "error_creating_invoice": "❌ خطأ في إنشاء الفاتورة. يرجى المحاولة مرة أخرى لاحقاً.",
        "error_getting_address": "❌ خطأ في الحصول على العنوان: {error}",
        "crypto_payment_instruction": """📖 <b>دليل التعليمات: كيفية الدفع من محفظة عملات مشفرة خارجية (ليس CryptoBot)</b>

سيرشدك هذا الدليل خطوة بخطوة لدفع ثمن عنصر باستخدام USDT من محفظة عملات مشفرة مختلفة (مثل MetaMask، Trust Wallet، Binance، إلخ).

<b>الخطوة 1: ابدأ CryptoBot</b>

انتقل إلى @CryptoBot في Telegram واضغط على زر "Start".

<b>الخطوة 2: افتح التطبيق المصغر</b>

انتقل أو شغّل التطبيق المصغر للبوت المحدد الذي تريد الدفع من خلاله. يتم ذلك عادة عن طريق النقر على زر "Menu" أو "Web App" داخل محادثة البوت.

<b>الخطوة 3: إنشاء عنوان إيداع</b>

داخل التطبيق المصغر للبوت:

• ابحث واضغط على زر "Top Up" أو "Deposit".
• اختر USDT كعملة مشفرة.
• اختر شبكتك المفضلة ("شبكتك").

⚠️ <b>مهم:</b> الشبكة التي تختارها هنا (مثل Tron TRC-20، Ethereum ERC-20، BSC BEP-20) <b>يجب أن تطابق</b> الشبكة التي تستخدمها لإرسال الأموال من محفظتك الخارجية. قد يؤدي الإرسال عبر الشبكة الخاطئة إلى فقدان دائم للأموال.

<b>الخطوة 4: أرسل الأموال من محفظتك الخارجية</b>

سترى الآن عنوان إيداع فريد (سلسلة طويلة من الأحرف والأرقام) ورمز QR.

• انسخ هذا العنوان بعناية أو استخدم رمز QR.
• انتقل إلى محفظتك الخارجية (التي ليست متصلة بـ CryptoBot).
• ابدأ تحويل USDT إلى العنوان المنسوخ، مع التأكد تمامًا من أن الشبكة هي نفسها التي اخترتها في الخطوة 3.
• أكد المعاملة. قد يستغرق التحويل بضع دقائق لإكماله.

<b>الخطوة 5: ادفع ثمن العنصر</b>

• انتظر حتى يتم إضافة USDT إلى رصيدك في @CryptoBot. ستصلك إشعار من CryptoBot.
• بمجرد توفر الأموال، ارجع إلى شاشة الدفع في التطبيق المصغر للبوت الآخر.
• اختر "CryptoBot" كطريقة الدفع الخاصة بك.
• سيفتح فاتورة دفع. أكد وادفع الفاتورة مباشرة من محفظة @CryptoBot الممولة الآن.

<b>معلومات إضافية مهمة:</b>

<b>التحقق المزدوج من العناوين والشبكات:</b> تحقق دائمًا من الأحرف الأربعة الأولى والأربعة الأخيرة من عنوان المحفظة قبل الإرسال. هذه هي الخطوة الأكثر أهمية.

<b>رسوم المعاملات:</b> اعلم أن محفظتك الخارجية ستفرض رسوم شبكة (gas fee) للمعاملة في الخطوة 4. هذه الرسوم منفصلة عن المبلغ الذي ترسله.

<b>استكشاف الأخطاء:</b> إذا لم تظهر أموالك في رصيد CryptoBot بعد 30 دقيقة، اتصل مباشرة بدعم CryptoBot عبر بوتهم وقدم لهم Transaction ID (TXID/Hash) من تحويل محفظتك الخارجية.""",
        "heleket_api_not_configured": "❌ لم يتم تكوين API الخاص بـ Heleket. اتصل بالمسؤول.",
        "creating_invoice": "⏳ إنشاء فاتورة...",
        "heleket_deposit_address": """💳 <b>إيداع الرصيد عبر {network_name}</b>

💰 <b>المبلغ للإيداع:</b> {amount:.2f}

📝 <b>عنوان الإيداع:</b>
<code>{wallet_address}</code>

📱 <b>التعليمات:</b>
1. أرسل <b>{amount:.2f} USDT</b> إلى العنوان المحدد
2. بعد الإرسال، اضغط "✅ دفعت"

⚠️ <b>مهم:</b>
• أرسل الأموال فقط إلى العنوان المحدد
• استخدم الشبكة <b>{network_name}</b>
• بعد إرسال الأموال، قد تستغرق التأكيد بضع دقائق
• هذا العنوان دائم لك في شبكة {network_name}""",
        "stealer_description": """Software هو أداة قوية لجمع البيانات.

🛠️ <b>مساعدة مدى الحياة في إعداد البرنامج ومساعدة الدعم</b>
    
الميزات:
• جمع كلمات المرور والملفات التعريفية
• جمع بيانات البطاقات
• جمع محافظ العملات المشفرة
• والمزيد""",
        "enter_session_quantity": "📱 <b>أدخل عدد الجلسات:</b>\n\n<i>أدخل رقماً من 1 إلى 600</i>",
        "invalid_quantity": "❌ كمية غير صحيحة. الرجاء إدخال رقم موجب.",
        "session_limit": "❌ الحد الأقصى هو 600 جلسة في الطلب الواحد.",
        "action_cancelled": "❌ تم إلغاء العملية.",
        "confirm_purchase": "✅ تأكيد الشراء",
        "cancel": "❌ إلغاء",
        "prices_label": "الأسعار:",
        "session_tier_1_9": "1-9 جلسات",
        "session_tier_10_20": "10-20 جلسات",
        "session_tier_21_40": "21-40 جلسات",
        "session_tier_50_plus": "50+ جلسات",
        "per_piece": "للقطعة",
        "select_session_quantity": "اختر عدد الجلسات:",
        "session_quantity": "عدد الجلسات:",
        "price_per_piece": "السعر للقطعة:",
        "purchase_confirmation": "تأكيد الشراء",
        "total": "المجموع:",
        "deducted": "المخصوم:",
        "balance_remaining": "الرصيد المتبقي:",
        "purchase_completed": "تم إتمام الشراء بنجاح!",
        "confirm_purchase_prompt": "تأكيد الشراء:",
        "top_up_to_continue": "قم بإيداع الرصيد للمتابعة.",
        "traffic_title": "حركة المرور للـ software",
        "traffic_service": "تنظيم تدفق حركة المرور لجلسات Yandex وأغراض أخرى.",
        "traffic_volume": "باستمرار من 50 إلى 70 جلسة لكل إطلاق.",
        "traffic_features_title": "المميزات:",
        "traffic_feature_1": "يتم استخدام القنوات الم verifiedة والآمنة فقط.",
        "traffic_feature_2": "حركة المرور قريبة جداً من سلوك المستخدمين الحقيقيين.",
        "traffic_feature_3": "التكامل مع المنصات الشائعة لزيادة الكفاءة.",
        "traffic_feature_4": "ضمان الخصوصية والموثوقية.",
        "traffic_service_label": "الخدمة:",
        "traffic_volume_label": "الحجم:",
        "price_label": "السعر:",
        "buy_button": "شراء",
        "privacy_policy": """📜 <b>سياسة الخصوصية لـ ID Shop</b>

1. <b>أحكام عامة</b>
1.1 تحدد هذه السياسة كيفية معالجة وحماية معلومات مستخدمي ID Shop.
1.2 باستخدام البوت فإنك توافق تماماً على هذه السياسة.

2. <b>جمع المعلومات واستخدامها</b>
2.1 نحافظ على سرية جميع البيانات التي يقدمها المستخدمون. لا نجمع أو نخزن معلومات شخصية لا ترتبط مباشرة بعمل البوت.
2.2 يُحظر تماماً مشاركة أو كشف أي معلومات سرية عن العملاء أو المستخدمين لأطراف ثالثة.

3. <b>شروط توفير الوصول (بيع الجلسات)</b>
3.1 يوفر البوت جلسات لخدمات Yandex.
3.2 يتم تسليم الجلسة بالحالة التي تم الحصول عليها بها. لا نتحمل مسؤولية صلاحية الجلسة إذا:
• تم تغيير اسم الملف الأصلي؛
• تم تعديل بيانات الجلسة أو إتلافها من قبل المستخدم؛
• أصبحت الجلسة غير صالحة لأسباب خارجة عن إرادتنا.
3.3 إذا كانت الجلسة غير صالحة بسبب البائع فسنستبدلها بجلسة مماثلة، ويُتخذ القرار بشكل فردي من قبل الإدارة.

4. <b>قواعد سلوك المستخدمين</b>
4.1 يُحظر على المستخدمين:
• استخدام الألفاظ البذيئة أو الإهانات أو التهديدات؛
• إرسال الرسائل المزعجة أو التكرار المفرط؛
• الإفراط في استخدام الأحرف الكبيرة؛
• إعاقة عمل الدعم أو المستخدمين الآخرين.
4.2 يؤدي مخالفة القواعد إلى عقوبات قد تشمل الحظر الدائم دون تعويض.

5. <b>أحكام ختامية</b>
5.1 يحق لإدارة البوت تعديل سياسة الخصوصية.
5.2 استمرار استخدام البوت بعد التعديلات يعني موافقتك على النسخة المحدثة من السياسة.""",
    }
}

def get_text(key: str, language: str = "ru", **kwargs) -> str:
    """Получить переведённый текст"""
    return TRANSLATIONS.get(language, TRANSLATIONS["ru"]).get(key, key).format(**kwargs)

