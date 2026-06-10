import asyncio
import os
import sys
import logging
import time
import hmac
import hashlib
import base64
import aiosqlite
import requests
import random
import string
import zipfile
import tempfile
from datetime import datetime, timezone
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

from database import Database
from keyboards import *
from translations import get_text, TRANSLATIONS

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
# Безопасная обработка ADMIN_IDS
admin_ids_str = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = []
if admin_ids_str:
    for x in admin_ids_str.split(","):
        x = x.strip()
        if x:
            try:
                ADMIN_IDS.append(int(x))
            except ValueError:
                logger.warning(f"Неверный ID админа: {x}")

CHANNEL_ID = os.getenv("CHANNEL_ID", "")
REVIEWS_CHANNEL_ID = os.getenv("REVIEWS_CHANNEL_ID", "")

# CryptoBot API настройки
CRYPTOBOT_API_TOKEN = os.getenv("CRYPTOBOT_API_TOKEN", "")
CRYPTOBOT_API_URL = "https://pay.crypt.bot/api/"

# CryptoCloud API настройки
CRYPTOCLOUD_SHOP_ID = os.getenv("CRYPTOCLOUD_SHOP_ID", "")
CRYPTOCLOUD_API_KEY = os.getenv("CRYPTOCLOUD_API_KEY", "")
CRYPTOCLOUD_API_URL = "https://api.cryptocloud.plus/v1/"

# Маппинг сетей на валюты CryptoCloud (все сети используют USDT)
# В API CryptoCloud используются коды с подчеркиванием: USDT_TRC20, USDT_ERC20, USDT_BSC, USDT_TON
CRYPTOCLOUD_CURRENCIES = {
    "TRC20": "USDT_TRC20",  # USDT в сети Tron (TRC20)
    "BEP20": "USDT_BSC",    # USDT в сети Binance Smart Chain (BEP20)
    "ETH": "USDT_ERC20",    # USDT в сети Ethereum (ERC20)
    "TON": "USDT_TON"       # USDT в сети The Open Network (TON)
}

# Проверка токена
if not BOT_TOKEN or BOT_TOKEN == "your_bot_token_here":
    print("❌ ОШИБКА: Токен бота не указан!")
    print("📝 Создайте файл .env и укажите BOT_TOKEN")
    print("📝 Или отредактируйте существующий .env файл")
    print("\nПример:")
    print("BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz")
    sys.exit(1)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
db = Database()


# FSM States
class PaymentStates(StatesGroup):
    waiting_amount = State()
    waiting_withdraw_amount = State()
    waiting_exchange_amount = State()
    waiting_crypto_network = State()
    waiting_session_quantity = State()


class AdminStates(StatesGroup):
    waiting_price = State()
    waiting_balance_user = State()
    waiting_balance_amount = State()
    waiting_ban_user = State()
    waiting_ban_reason = State()
    waiting_broadcast = State()


# Вспомогательная функция для отправки сообщения без удаления предыдущего
async def send_and_delete_previous(message: Message, state: FSMContext, text: str, reply_markup=None, parse_mode=None, main_keyboard=None):
    """Отправляет сообщение без удаления предыдущих сообщений бота"""
    data = await state.get_data()
    last_message_id = data.get('last_bot_message_id')
    temp_keyboard_message_id = data.get('temp_keyboard_message_id')
    
    # НЕ удаляем предыдущее сообщение бота - меню должны оставаться видимыми
    
    # НЕ удаляем сообщение с клавиатурой - оно должно оставаться видимым
    
    # Если передан main_keyboard, используем его как ReplyKeyboard
    # В aiogram можно передать только один тип клавиатуры, поэтому если есть main_keyboard,
    # используем его, иначе используем reply_markup (InlineKeyboard)
    if main_keyboard:
        sent_message = await message.answer(text, reply_markup=main_keyboard, parse_mode=parse_mode)
    else:
        sent_message = await message.answer(text, reply_markup=reply_markup, parse_mode=parse_mode)
    
    # Сохраняем message_id нового сообщения
    await state.update_data(last_bot_message_id=sent_message.message_id)
    
    return sent_message


# Проверка подписки
async def check_subscription(user_id: int) -> bool:
    """Проверка подписки на канал и канал отзывов"""
    if not CHANNEL_ID and not REVIEWS_CHANNEL_ID:
        return True
    
    # Проверка основного канала
    if CHANNEL_ID:
        try:
            # Обработка разных форматов ID канала
            channel_identifier = CHANNEL_ID.strip()
            if channel_identifier.startswith("https://t.me/"):
                channel_identifier = "@" + channel_identifier.split("/")[-1]
            elif channel_identifier.startswith("http"):
                channel_identifier = "@" + channel_identifier.split("/")[-1]
            elif channel_identifier.startswith("-"):
                # Числовой ID канала (например, -1001234567890)
                try:
                    channel_identifier = int(channel_identifier)
                except ValueError:
                    pass
            
            member = await bot.get_chat_member(channel_identifier, user_id)
            # Проверяем статус подписки
            # Допустимые статусы: member, administrator, creator, restricted (ограниченный доступ, но подписан)
            if member.status in ['left', 'kicked']:
                logger.info(f"Пользователь {user_id} не подписан на канал {CHANNEL_ID}, статус: {member.status}")
                return False
            elif member.status not in ['member', 'administrator', 'creator', 'restricted']:
                logger.warning(f"Неизвестный статус подписки для пользователя {user_id} на канал {CHANNEL_ID}: {member.status}")
                return False
        except Exception as e:
            logger.error(f"Ошибка проверки подписки на канал {CHANNEL_ID}: {e}")
            # Если ошибка - считаем что не подписан для безопасности
            return False
    
    # Проверка канала отзывов
    if REVIEWS_CHANNEL_ID:
        try:
            # Обработка разных форматов ID канала
            reviews_identifier = REVIEWS_CHANNEL_ID.strip()
            if reviews_identifier.startswith("https://t.me/"):
                reviews_identifier = "@" + reviews_identifier.split("/")[-1]
            elif reviews_identifier.startswith("http"):
                reviews_identifier = "@" + reviews_identifier.split("/")[-1]
            elif reviews_identifier.startswith("-"):
                # Числовой ID канала (например, -1001234567890)
                try:
                    reviews_identifier = int(reviews_identifier)
                except ValueError:
                    pass
            
            member = await bot.get_chat_member(reviews_identifier, user_id)
            # Проверяем статус подписки
            if member.status in ['left', 'kicked']:
                logger.info(f"Пользователь {user_id} не подписан на канал отзывов {REVIEWS_CHANNEL_ID}, статус: {member.status}")
                return False
            elif member.status not in ['member', 'administrator', 'creator', 'restricted']:
                logger.warning(f"Неизвестный статус подписки для пользователя {user_id} на канал отзывов {REVIEWS_CHANNEL_ID}: {member.status}")
                return False
        except Exception as e:
            logger.error(f"Ошибка проверки подписки на канал отзывов {REVIEWS_CHANNEL_ID}: {e}")
            # Если ошибка - считаем что не подписан для безопасности
            return False
    
    return True


# Проверка перед каждым действием
async def check_user_access(user_id: int, language: str = "ru", send_func=None) -> bool:
    """Проверка доступа пользователя (для сообщений и callback)"""
    user = await db.get_user(user_id)
    if not user:
        await db.create_user(user_id, None)
        user = await db.get_user(user_id)
    
    language = user.get('language', 'ru')
    
    # Проверка бана
    if user['is_shadow_banned']:
        return False  # Теневой бан - бот не отвечает
    
    if user['is_banned']:
        if user['ban_until']:
            from datetime import datetime
            ban_until = datetime.fromisoformat(user['ban_until'])
            if datetime.now() < ban_until:
                if send_func:
                    ban_until_str = ban_until.strftime('%d.%m.%Y %H:%M')
                    await send_func(get_text("banned_until", language, ban_until=ban_until_str, reason=user['ban_reason']), parse_mode='HTML')
                return False
            else:
                await db.unban_user(user_id)
        else:
            if send_func:
                await send_func(get_text("banned_forever", language, reason=user['ban_reason']), parse_mode='HTML')
            return False
    
    # Проверка подписки
    if not await check_subscription(user_id):
        if send_func:
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            keyboard = InlineKeyboardMarkup(inline_keyboard=[])
            
            if CHANNEL_ID:
                channel_url = CHANNEL_ID if CHANNEL_ID.startswith("http") else f"https://t.me/{CHANNEL_ID.lstrip('@')}"
                keyboard.inline_keyboard.append([InlineKeyboardButton(
                    text=get_text("channel_button", language), 
                    url=channel_url
                )])
            
            if REVIEWS_CHANNEL_ID:
                reviews_url = REVIEWS_CHANNEL_ID if REVIEWS_CHANNEL_ID.startswith("http") else f"https://t.me/{REVIEWS_CHANNEL_ID.lstrip('@')}"
                keyboard.inline_keyboard.append([InlineKeyboardButton(
                    text=get_text("reviews_button", language), 
                    url=reviews_url
                )])
            
            await send_func(get_text("not_subscribed", language), reply_markup=keyboard, parse_mode='HTML')
        return False
    
    return True


@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Обработчик команды /start"""
    await state.clear()
    
    # Обработка реферальной ссылки
    referrer_id = None
    if len(message.text.split()) > 1:
        ref_code = message.text.split()[1]
        if ref_code.startswith("ref"):
            try:
                referrer_id = int(ref_code[3:])
            except:
                pass
    
    user = await db.get_user(message.from_user.id)
    is_new_user = False
    
    if not user:
        # Новый пользователь - создаём
        await db.create_user(message.from_user.id, message.from_user.username, referrer_id)
        user = await db.get_user(message.from_user.id)
        is_new_user = True
        
        # Начисление реферального бонуса рефереру
        if referrer_id and referrer_id != message.from_user.id:
            ref_bonus = 50.0  # Можно настроить
            await db.update_user_balance(referrer_id, ref_bonus, "ref")
            await db.add_transaction(referrer_id, "ref_earn", ref_bonus, f"Реферал зарегистрировался")
    
    if is_new_user:
        # Первый раз - показываем выбор языка
        # Отправка стартового сообщения с картинкой
        # photo = FSInputFile("start_image.jpg")  # Добавьте картинку
        # await message.answer_photo(photo, caption=get_text("start", user['language']), reply_markup=get_language_keyboard())
        sent_message = await message.answer(get_text("start", user.get('language', 'ru')), reply_markup=get_language_keyboard())
        await state.update_data(last_bot_message_id=sent_message.message_id)
    else:
        # Пользователь уже существует - показываем приветствие и главное меню
        language = user.get('language', 'ru')
        welcome_text = get_text("welcome_back", language)
        await send_and_delete_previous(message, state, welcome_text, main_keyboard=get_main_keyboard(language), parse_mode='HTML')


@dp.callback_query(F.data.startswith("lang_"))
async def set_language(callback: CallbackQuery, state: FSMContext):
    """Установка языка"""
    lang_code = callback.data.split("_")[1]
    lang_map = {"ru": "ru", "en": "en", "es": "es", "ar": "ar"}
    language = lang_map.get(lang_code, "ru")
    
    async with aiosqlite.connect(db.db_path) as conn:
        await conn.execute("UPDATE users SET language = ? WHERE user_id = ?", (language, callback.from_user.id))
        await conn.commit()
    
    lang_names = {"ru": "Русский", "en": "English", "es": "Español", "ar": "العربية"}
    lang_name = lang_names.get(language, language)
    # Передаём language как позиционный аргумент для выбора языка перевода
    # и lang_name через kwargs для форматирования строки
    text = TRANSLATIONS.get(language, TRANSLATIONS["ru"]).get("language_changed", "✅ Язык изменён").format(language=lang_name)
    await callback.answer(text)
    
    # Приветствие на выбранном языке
    # Нельзя использовать edit_text с ReplyKeyboard, поэтому отправляем новое сообщение
    welcome_text = get_text("welcome_back", language)
    # НЕ удаляем предыдущее сообщение - меню должны оставаться видимыми
    sent_message = await bot.send_message(
        callback.from_user.id,
        welcome_text,
        reply_markup=get_main_keyboard(language),
        parse_mode='HTML'
    )
    # Сохраняем message_id в FSM
    await state.update_data(last_bot_message_id=sent_message.message_id)


@dp.message(F.text.in_(["👤 Профиль", "👤 Profile", "👤 Perfil", "👤 الملف الشخصي"]))
async def show_profile(message: Message, state: FSMContext):
    """Показать профиль"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    if user['username']:
        username = f"<code>@{user['username']}</code>"
    else:
        username = get_text("username_not_set", user['language'])
    
    profile_text = get_text("profile", user['language'],
                          username=username,
                          user_id=user['user_id'],
                          accounts_bought=user['accounts_bought'],
                          balance=f"{user['balance']:.2f}",
                          ref_count=user['ref_count'],
                          ref_balance=f"{user['ref_balance']:.2f}")
    
    # Отправляем сообщение с InlineKeyboard, но сохраняем ReplyKeyboard (главное меню)
    # В Telegram нельзя одновременно иметь InlineKeyboard и ReplyKeyboard в одном сообщении
    # Поэтому отправляем сообщение с InlineKeyboard, а затем устанавливаем ReplyKeyboard через отдельное сообщение
    data = await state.get_data()
    last_message_id = data.get('last_bot_message_id')
    
    # НЕ удаляем предыдущее сообщение бота - меню должны оставаться видимыми
    
    # Отправляем новое сообщение с InlineKeyboard
    sent_message = await message.answer(
        profile_text, 
        reply_markup=get_profile_keyboard(user['language']), 
        parse_mode='HTML'
    )
    
    # Сохраняем message_id основного сообщения
    await state.update_data(last_bot_message_id=sent_message.message_id)


@dp.callback_query(F.data == "wallet")
async def show_wallet(callback: CallbackQuery):
    """Показать кошелёк"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    wallet_text = get_text("wallet", user['language'],
                          balance=f"{user['balance']:.2f}",
                          ref_balance=f"{user['ref_balance']:.2f}")
    
    await callback.message.edit_text(wallet_text, reply_markup=get_wallet_keyboard(user['language']), parse_mode='HTML')


@dp.callback_query(F.data == "deposit")
async def deposit(callback: CallbackQuery):
    """Пополнение баланса"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    await callback.message.edit_text(
        get_text("deposit", user['language']),
        reply_markup=get_payment_keyboard(user['language']),
        parse_mode='HTML'
    )


@dp.callback_query(F.data.in_(["pay_kb", "pay_crypto", "pay_okx"]))
async def payment_method(callback: CallbackQuery, state: FSMContext):
    """Выбор метода оплаты"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    
    if callback.data == "pay_kb":
        # CryptoBot - запрашиваем сумму
        await callback.message.edit_text(
            get_text("deposit_through", user['language'], payment_type=get_text("payment_kb", user['language'])),
            reply_markup=None,
            parse_mode='HTML'
        )
        await state.set_state(PaymentStates.waiting_amount)
        await state.update_data(payment_type="cryptobot", payment_method="CryptoBot")
    else:
        # Криптовалюта через CryptoCloud - запрашиваем сумму
        payment_type = get_text("payment_crypto", user['language'])
        await callback.message.edit_text(
            get_text("deposit_through", user['language'], payment_type=payment_type),
            reply_markup=None,
            parse_mode='HTML'
        )
        await state.set_state(PaymentStates.waiting_amount)
        await state.update_data(payment_type=payment_type, payment_method="cryptocloud")


@dp.message(PaymentStates.waiting_amount)
async def process_deposit_amount(message: Message, state: FSMContext):
    """Обработка суммы пополнения"""
    try:
        amount = float(message.text)
        user = await db.get_user(message.from_user.id)
        if amount <= 0:
            await message.answer(get_text("amount_must_be_positive", user['language']))
            return
        
        data = await state.get_data()
        payment_method = data.get("payment_method", "manual")
        
        if payment_method == "CryptoBot":
            # Создаём invoice через CryptoBot
            if not CRYPTOBOT_API_TOKEN:
                await message.answer(get_text("cryptobot_api_not_configured", user['language']), parse_mode='HTML')
                await state.clear()
                return
            
            # Добавляем комиссию 3% к сумме для CryptoBot
            total_with_fee = amount * 1.03
            
            # Получаем username бота
            bot_info = await bot.get_me()
            bot_username = bot_info.username if bot_info.username else "bot"
            
            # Создаём invoice через CryptoBot API
            payload = {
                'asset': 'USDT',
                'amount': f'{total_with_fee:.2f}',
                'description': f'Пополнение баланса на {amount:.2f}',
                'hidden_message': 'Спасибо за пополнение!',
                'paid_btn_name': 'viewItem',
                'paid_btn_url': f'https://t.me/{bot_username}',
                'payload': f'deposit:{message.from_user.id}:{amount}'
            }
            headers = {'Crypto-Pay-API-Token': CRYPTOBOT_API_TOKEN}
            
            logger.info(f"Creating CryptoBot invoice with payload: {payload}")
            
            try:
                resp = requests.post(CRYPTOBOT_API_URL + 'createInvoice', json=payload, headers=headers, timeout=10)
                logger.info(f"CryptoBot createInvoice response status: {resp.status_code}")
                logger.info(f"CryptoBot createInvoice response: {resp.text}")
                
                invoice_url = None
                invoice_id = None
                if resp.ok:
                    data_json = resp.json()
                    logger.info(f"Parsed createInvoice response: {data_json}")
                    
                    if data_json.get('ok') and data_json.get('result'):
                        invoice_url = data_json['result']['pay_url']
                        invoice_id = data_json['result']['invoice_id']
                        logger.info(f"Created invoice - URL: {invoice_url}, ID: {invoice_id}")
                    else:
                        logger.error(f"Unexpected createInvoice response structure: {data_json}")
                        await message.answer(get_text("error_creating_invoice", user['language']), parse_mode='HTML')
                        await state.clear()
                        return
                else:
                    logger.error(f"Failed to create invoice: {resp.status_code} - {resp.text}")
                    await message.answer(get_text("error_creating_invoice", user['language']), parse_mode='HTML')
                    await state.clear()
                    return
                
                # Создаём транзакцию с invoice_id в description
                transaction_desc = f"{get_text('transaction_deposit', user['language'], payment_type='CryptoBot')} (invoice_id:{invoice_id})"
                await db.add_transaction(message.from_user.id, "deposit", amount, transaction_desc, "pending")
                
                # Создаём клавиатуру с кнопками оплаты
                # Передаем invoice_id и amount в callback_data, чтобы не зависеть от state
                builder = InlineKeyboardBuilder()
                builder.add(InlineKeyboardButton(text=get_text("pay_button", user['language']), url=invoice_url))
                builder.add(InlineKeyboardButton(text=get_text("i_paid", user['language']), callback_data=f"cryptobot_paid_{invoice_id}_{amount}"))
                builder.adjust(1, 1)
                
                text = get_text("cryptobot_deposit", user['language'], total_with_fee=total_with_fee)
                
                await message.answer(
                    text,
                    reply_markup=builder.as_markup(),
                    parse_mode='HTML'
                )
                
                # Сохраняем данные для проверки оплаты
                await state.update_data(
                    invoice_id=invoice_id,
                    amount=amount,
                    total_with_fee=total_with_fee
                )
                
            except Exception as e:
                logger.error(f"Error creating CryptoBot invoice: {e}", exc_info=True)
                await message.answer(get_text("error_creating_invoice", user['language']), parse_mode='HTML')
                await state.clear()
        else:
            # Криптовалюта через CryptoCloud - показываем выбор сети
            await state.update_data(amount=amount)
            await state.set_state(PaymentStates.waiting_crypto_network)
            
            text = get_text("crypto_deposit_choose_network", user['language'], amount=amount)
            
            await message.answer(
                text,
                reply_markup=get_crypto_network_keyboard(user['language']),
                parse_mode='HTML'
            )
            
    except ValueError:
        user = await db.get_user(message.from_user.id)
        await message.answer(get_text("enter_correct_amount", user['language']))


@dp.callback_query(F.data.startswith("cryptobot_paid_"))
async def process_cryptobot_paid(callback: CallbackQuery, state: FSMContext):
    """Проверка оплаты через CryptoBot"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    # Извлекаем invoice_id и amount из callback_data
    try:
        parts = callback.data.split("_")
        if len(parts) >= 4:
            invoice_id = int(parts[2])
            amount = float(parts[3])
        else:
            # Fallback: пытаемся получить из state (для обратной совместимости)
            data = await state.get_data()
            invoice_id = data.get('invoice_id')
            amount = data.get('amount')
            if not invoice_id or not amount:
                await callback.answer(get_text("payment_not_found", user['language']), show_alert=True)
                return
    except (ValueError, IndexError):
        user = await db.get_user(callback.from_user.id)
        await callback.answer(get_text("payment_data_error", user['language']), show_alert=True)
        return
    
    user = await db.get_user(callback.from_user.id)
    
    logger.info(f"Checking payment for invoice_id: {invoice_id}, amount: {amount}")
    
    # Проверка статуса оплаты через CryptoBot API
    headers = {'Crypto-Pay-API-Token': CRYPTOBOT_API_TOKEN}
    try:
        url = CRYPTOBOT_API_URL + f'getInvoices?invoice_ids={invoice_id}'
        logger.info(f"Requesting to: {url}")
        
        resp = requests.get(url, headers=headers, timeout=10)
        logger.info(f"Response status: {resp.status_code}")
        logger.info(f"Response content: {resp.text}")
        
        paid = False
        
        if resp.ok:
            data_json = resp.json()
            logger.info(f"Parsed JSON: {data_json}")
            
            # Проверяем структуру ответа
            if data_json.get('ok') and data_json.get('result'):
                # CryptoBot API возвращает result.items массив
                if 'items' in data_json['result']:
                    invoices = data_json['result']['items']
                else:
                    invoices = data_json['result']
                
                if len(invoices) > 0:
                    invoice = invoices[0]
                    invoice_status = invoice.get('status')
                    logger.info(f"Invoice status: {invoice_status}")
                    
                    if invoice_status == 'paid':
                        paid = True
                        logger.info("Payment confirmed as paid")
                    else:
                        logger.info(f"Payment status is: {invoice_status}")
                else:
                    logger.warning("No invoices found in response")
            else:
                logger.warning(f"Response structure unexpected: {data_json}")
        else:
            logger.error(f"HTTP error: {resp.status_code}")
        
        if paid:
            # Проверяем, не был ли баланс уже пополнен (защита от повторного пополнения)
            # Ищем последнюю транзакцию с этим invoice_id в description
            async with aiosqlite.connect(db.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute(
                    "SELECT * FROM transactions WHERE user_id = ? AND type = 'deposit' AND status = 'completed' AND description LIKE ? ORDER BY created_at DESC LIMIT 1",
                    (callback.from_user.id, f"%invoice_id:{invoice_id}%")
                ) as cursor:
                    existing = await cursor.fetchone()
            
            if existing:
                # Баланс уже был пополнен
                updated_user = await db.get_user(callback.from_user.id)
                text = get_text("balance_already_topped_up", user['language'], amount=amount, balance=updated_user['balance'])
                await callback.message.edit_text(text, parse_mode='HTML')
                await callback.answer(get_text("balance_already_topped_up_alert", user['language']), show_alert=True)
                await state.clear()
                return
            
            # Пополняем баланс пользователя
            await db.update_user_balance(callback.from_user.id, amount)
            
            # Обновляем существующую pending транзакцию на completed
            async with aiosqlite.connect(db.db_path) as conn:
                await conn.execute(
                    "UPDATE transactions SET status = 'completed' WHERE user_id = ? AND type = 'deposit' AND status = 'pending' AND description LIKE ?",
                    (callback.from_user.id, f"%invoice_id:{invoice_id}%")
                )
                await conn.commit()
            
            # Получаем обновленный баланс
            updated_user = await db.get_user(callback.from_user.id)
            
            text = get_text("balance_topped_up_success", user['language'], amount=amount, balance=updated_user['balance'])
            
            await callback.message.edit_text(text, parse_mode='HTML')
            await callback.answer(get_text("balance_topped_up_alert", user['language']), show_alert=True)
            logger.info(f"Balance updated successfully for user {callback.from_user.id}: +{amount:.2f}")
            await state.clear()
        else:
            # Не очищаем state, чтобы пользователь мог попробовать еще раз
            await callback.answer(get_text("payment_not_paid", user['language']), show_alert=True)
            logger.warning("Payment not confirmed as paid")
            
    except Exception as e:
        logger.error(f"Error checking CryptoBot payment: {e}", exc_info=True)
        await callback.answer(get_text("payment_check_error", user['language']), show_alert=True)


async def get_cryptocloud_static_wallet(user_id: int, network: str) -> dict:
    """Получение или создание статического кошелька для пользователя"""
    if not CRYPTOCLOUD_SHOP_ID or not CRYPTOCLOUD_API_KEY:
        return {'success': False, 'error': 'CryptoCloud API credentials not configured'}
    
    currency = CRYPTOCLOUD_CURRENCIES.get(network)
    if not currency:
        return {'success': False, 'error': f'Unknown network: {network}'}
    
    # Используем user_id как идентификатор клиента
    identify = str(user_id)
    
    # Для статических кошельков используется v2 API
    url = "https://api.cryptocloud.plus/v2/invoice/static/create"
    
    headers = {
        "Authorization": f"Token {CRYPTOCLOUD_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "shop_id": CRYPTOCLOUD_SHOP_ID,
        "currency": currency,
        "identify": identify
    }
    
    logger.info(f"CryptoCloud static wallet request: {data}")
    
    try:
        resp = requests.post(url, json=data, headers=headers, timeout=10)
        logger.info(f"CryptoCloud static wallet response status: {resp.status_code}")
        logger.info(f"CryptoCloud static wallet response: {resp.text}")
        
        if resp.ok:
            result = resp.json()
            if result.get('status') == 'success':
                # В CryptoCloud API v1 данные находятся в корне ответа
                return {
                    'success': True,
                    'address': result.get('address', ''),
                    'currency': result.get('currency', currency),
                    'identify': identify
                }
            else:
                error_msg = result.get('message', 'Unknown error')
                logger.error(f"CryptoCloud API error: {error_msg}")
                return {
                    'success': False,
                    'error': error_msg
                }
        else:
            logger.error(f"Failed to get CryptoCloud static wallet: {resp.status_code} - {resp.text}")
            return {
                'success': False,
                'error': f"HTTP {resp.status_code}: {resp.text}"
            }
    except Exception as e:
        logger.error(f"Error getting CryptoCloud static wallet: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


async def create_cryptocloud_invoice(user_id: int, amount: float, network: str, description: str) -> dict:
    """Создание инвойса через CryptoCloud API"""
    if not CRYPTOCLOUD_SHOP_ID or not CRYPTOCLOUD_API_KEY:
        return {'success': False, 'error': 'CryptoCloud API credentials not configured'}
    
    currency = CRYPTOCLOUD_CURRENCIES.get(network)
    if not currency:
        return {'success': False, 'error': f'Unknown network: {network}'}
    
    # Генерируем уникальный order_id
    order_id = f"deposit_{user_id}_{int(time.time())}"
    
    url = CRYPTOCLOUD_API_URL + "invoice/create"
    
    headers = {
        "Authorization": f"Token {CRYPTOCLOUD_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Формируем данные для запроса
    # Пробуем разные форматы валют - возможно нужен без подчеркивания
    data = {
        "shop_id": CRYPTOCLOUD_SHOP_ID,
        "amount": str(amount),
        "currency": currency,
        "order_id": order_id,
        "description": description
    }
    
    logger.info(f"CryptoCloud create invoice request: {data}")
    
    try:
        resp = requests.post(url, json=data, headers=headers, timeout=10)
        logger.info(f"CryptoCloud create invoice response status: {resp.status_code}")
        logger.info(f"CryptoCloud create invoice response: {resp.text}")
        
        if resp.ok:
            result = resp.json()
            if result.get('status') == 'success':
                # В CryptoCloud API v1 данные находятся в корне ответа, а не в result
                return {
                    'success': True,
                    'invoice_id': result.get('invoice_id'),
                    'order_id': order_id,
                    'payment_url': result.get('pay_url'),  # pay_url, а не link
                    'address': result.get('address', ''),  # address может отсутствовать
                    'amount': result.get('amount'),
                    'currency': result.get('currency'),
                    'status': 'pending'  # Статус по умолчанию
                }
            else:
                error_msg = result.get('message', 'Unknown error')
                logger.error(f"CryptoCloud API error: {error_msg}")
                return {
                    'success': False,
                    'error': error_msg
                }
        else:
            logger.error(f"Failed to create CryptoCloud invoice: {resp.status_code} - {resp.text}")
            return {
                'success': False,
                'error': f"HTTP {resp.status_code}: {resp.text}"
            }
    except Exception as e:
        logger.error(f"Error creating CryptoCloud invoice: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


async def check_cryptocloud_invoice_status(invoice_id: str) -> dict:
    """Проверка статуса инвойса через CryptoCloud API"""
    if not CRYPTOCLOUD_SHOP_ID or not CRYPTOCLOUD_API_KEY:
        return {'success': False, 'error': 'CryptoCloud API credentials not configured'}
    
    url = CRYPTOCLOUD_API_URL + "invoice/status"
    
    headers = {
        "Authorization": f"Token {CRYPTOCLOUD_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "shop_id": CRYPTOCLOUD_SHOP_ID,
        "invoice_id": invoice_id
    }
    
    try:
        resp = requests.post(url, json=data, headers=headers, timeout=10)
        logger.info(f"CryptoCloud invoice status response status: {resp.status_code}")
        logger.info(f"CryptoCloud invoice status response: {resp.text}")
        
        if resp.ok:
            result = resp.json()
            if result.get('status') == 'success':
                invoice_data = result.get('result', {})
                return {
                    'success': True,
                    'status': invoice_data.get('status'),
                    'amount': invoice_data.get('amount'),
                    'currency': invoice_data.get('currency'),
                    'address': invoice_data.get('address')
                }
            else:
                error_msg = result.get('message', 'Unknown error')
                return {
                    'success': False,
                    'error': error_msg
                }
        else:
            logger.error(f"Failed to check CryptoCloud invoice: {resp.status_code} - {resp.text}")
            return {
                'success': False,
                'error': f"HTTP {resp.status_code}: {resp.text}"
            }
    except Exception as e:
        logger.error(f"Error checking CryptoCloud invoice: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


async def create_coingate_order(user_id: int, amount: float, network: str, description: str) -> dict:
    """Создание заказа через CoinGate API"""
    if not COINGATE_API_TOKEN:
        raise ValueError("CoinGate API токен не настроен")
    
    # Получаем валюту для сети
    receive_currency = COINGATE_CURRENCIES.get(network, "USDT")
    
    # Генерируем уникальный order_id
    order_id = f"deposit_{user_id}_{int(time.time())}"
    
    # Получаем URL бота для success/cancel страниц
    bot_info = await bot.get_me()
    bot_username = bot_info.username if bot_info.username else "bot"
    
    headers = {
        'Authorization': f'Bearer {COINGATE_API_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    data = {
        'order_id': order_id,
        'price_amount': amount,
        'price_currency': 'USD',  # Сумма в USD
        'receive_currency': receive_currency,
        'title': description,
        'callback_url': '',  # Можно настроить webhook если есть публичный сервер
        'cancel_url': f'https://t.me/{bot_username}',
        'success_url': f'https://t.me/{bot_username}',
        'token': order_id  # Для идентификации заказа
    }
    
    try:
        resp = requests.post(COINGATE_API_URL, json=data, headers=headers, timeout=10)
        logger.info(f"CoinGate create order response status: {resp.status_code}")
        logger.info(f"CoinGate create order response: {resp.text}")
        
        if resp.ok:
            result = resp.json()
            return {
                'success': True,
                'order_id': order_id,
                'payment_url': result.get('payment_url'),
                'status': result.get('status'),
                'id': result.get('id')
            }
        else:
            logger.error(f"Failed to create CoinGate order: {resp.status_code} - {resp.text}")
            return {
                'success': False,
                'error': resp.text
            }
    except Exception as e:
        logger.error(f"Error creating CoinGate order: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


async def check_coingate_order_status(order_id: str) -> dict:
    """Проверка статуса заказа через CoinGate API"""
    if not COINGATE_API_TOKEN:
        return {'success': False, 'error': 'API token not configured'}
    
    headers = {
        'Authorization': f'Bearer {COINGATE_API_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    try:
        url = f"{COINGATE_API_URL}/{order_id}"
        resp = requests.get(url, headers=headers, timeout=10)
        
        if resp.ok:
            result = resp.json()
            return {
                'success': True,
                'status': result.get('status'),
                'payment_url': result.get('payment_url'),
                'price_amount': result.get('price_amount'),
                'receive_amount': result.get('receive_amount'),
                'receive_currency': result.get('receive_currency')
            }
        else:
            logger.error(f"Failed to check CoinGate order: {resp.status_code} - {resp.text}")
            return {
                'success': False,
                'error': resp.text
            }
    except Exception as e:
        logger.error(f"Error checking CoinGate order: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


@dp.callback_query(F.data.startswith("network_"))
async def process_crypto_network(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора сети для пополнения криптовалютой"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    # Извлекаем название сети
    network = callback.data.split("_")[1]
    user = await db.get_user(callback.from_user.id)
    data = await state.get_data()
    amount = data.get("amount")
    payment_method = data.get("payment_method", "cryptocloud")
    
    if not amount:
        await callback.answer(get_text("payment_not_found", user['language']), show_alert=True)
        await state.clear()
        return
    
    # Создаём инвойс через CryptoCloud API
    if not CRYPTOCLOUD_SHOP_ID or not CRYPTOCLOUD_API_KEY:
        await callback.answer(get_text("cryptocloud_api_not_configured", user['language']), show_alert=True)
        await state.clear()
        return
    
    await callback.answer(get_text("creating_invoice", user['language']))
    
    # Создаём инвойс через CryptoCloud API (в ответе может быть адрес)
    payment_type = get_text("payment_crypto", user['language"])
    description = f"{get_text('transaction_deposit', user['language'], payment_type=f'{payment_type} ({network})')}"
    invoice_result = await create_cryptocloud_invoice(callback.from_user.id, amount, network, description)
    
    if not invoice_result.get('success'):
        error_msg = invoice_result.get('error', get_text("error_creating_invoice", user['language']))
        await callback.message.edit_text(
            get_text("error_getting_address", user['language'], error=error_msg),
            parse_mode='HTML'
        )
        await state.clear()
        return
    
    # Пытаемся получить адрес из инвойса
    wallet_address = invoice_result.get('address', '')
    payment_url = invoice_result.get('payment_url', '')
    
    # Если адреса нет в инвойсе, пытаемся получить статический кошелек (только для production режима)
    if not wallet_address:
        logger.info("Address not found in invoice, trying static wallet...")
        wallet_result = await get_cryptocloud_static_wallet(callback.from_user.id, network)
        if wallet_result.get('success') and wallet_result.get('address'):
            wallet_address = wallet_result['address']
            logger.info(f"Static wallet address obtained: {wallet_address}")
        else:
            logger.warning(f"Static wallet failed: {wallet_result.get('error', 'Unknown error')}")
    
    # Если адреса нет, используем ссылку на оплату (fallback)
    if not wallet_address and payment_url:
        # Показываем ссылку на оплату вместо адреса
        wallet_address = payment_url  # Временно используем URL как "адрес" для отображения
        logger.info("Using payment URL as fallback since address is not available")
    
    invoice_id = invoice_result.get('invoice_id', '')
    
    # Создаём транзакцию
    transaction_desc = f"{description} (network:{network},address:{wallet_address}"
    if invoice_id:
        transaction_desc += f",invoice_id:{invoice_id}"
    transaction_desc += ")"
    await db.add_transaction(callback.from_user.id, "deposit", amount, transaction_desc, "pending")
    
    # Получаем название сети из переводов
    network_names_dict = TRANSLATIONS.get(user['language'], TRANSLATIONS["ru"]).get("network_names", {})
    if isinstance(network_names_dict, dict):
        network_name = network_names_dict.get(network, network)
    else:
        # Fallback если network_names не словарь
        network_names = {
            "TRC20": "TRC20 (Tron) - USDT",
            "TON": "TON (The Open Network) - USDT",
            "BEP20": "BEP20 (Binance Smart Chain) - USDT",
            "ETH": "ETH (Ethereum) - USDT"
        }
        network_name = network_names.get(network, network)
    
    # Создаём клавиатуру с кнопками
    builder = InlineKeyboardBuilder()
    i_paid_button_text = get_text("i_paid", user['language']) or "✅ Я оплатил"
    back_button_text = get_text("back_to_wallet", user['language']) or "◀️ Назад в кошелёк"
    
    # Используем invoice_id если есть, иначе network и amount
    if invoice_id:
        callback_data = f"cryptocloud_paid_{invoice_id}_{amount}"
    else:
        callback_data = f"cryptocloud_paid_{network}_{amount}"
    
    # Формируем текст с адресом для оплаты
    # Если wallet_address это URL, показываем ссылку, иначе адрес
    if wallet_address.startswith('http'):
        # Это ссылка на оплату, показываем её как кнопку
        pay_button_text = get_text("pay_button", user['language']) or "💸 Оплатить"
        text = (
            f"💳 <b>Пополнение баланса через {network_name}</b>\n\n"
            f"💰 <b>Сумма к пополнению:</b> {amount:.2f}\n\n"
            f"📱 <b>Инструкция:</b>\n"
            f"1. Нажмите кнопку \"{pay_button_text}\" для перехода на страницу оплаты\n"
            f"2. Оплатите {amount:.2f} USDT через CryptoCloud\n"
            f"3. После оплаты нажмите \"{i_paid_button_text}\"\n\n"
            f"⚠️ <b>Важно:</b>\n"
            f"• Используйте сеть <b>{network_name}</b>\n"
            f"• После оплаты подтверждение может занять несколько минут"
        )
        # Добавляем кнопку оплаты в начало
        if pay_button_text:
            builder.add(InlineKeyboardButton(text=pay_button_text, url=wallet_address))
    else:
        # Это обычный адрес кошелька
        text = get_text("cryptocloud_deposit_address", user['language'], 
                       network_name=network_name, 
                       amount=amount, 
                       wallet_address=wallet_address)
    
    if i_paid_button_text:
        builder.add(InlineKeyboardButton(text=i_paid_button_text, callback_data=callback_data))
    if back_button_text:
        builder.add(InlineKeyboardButton(text=back_button_text, callback_data="back_to_wallet"))
    builder.adjust(1, 1, 1)
    
    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode='HTML')
    await callback.answer()
    await state.clear()


@dp.callback_query(F.data.startswith("cryptocloud_paid_"))
async def process_cryptocloud_paid(callback: CallbackQuery, state: FSMContext):
    """Проверка оплаты через CryptoCloud (статический кошелек)"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    # Извлекаем network и amount из callback_data
    try:
        parts = callback.data.split("_")
        network = parts[2]
        amount = float(parts[3])
    except (ValueError, IndexError):
        user = await db.get_user(callback.from_user.id)
        await callback.answer(get_text("payment_data_error", user['language']), show_alert=True)
        return
    
    user = await db.get_user(callback.from_user.id)
    
    logger.info(f"Checking CryptoCloud payment for network: {network}, amount: {amount}")
    
    # Ищем pending транзакцию для этого пользователя и сети
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        async with conn.execute(
            "SELECT * FROM transactions WHERE user_id = ? AND type = 'deposit' AND status = 'pending' AND description LIKE ? ORDER BY created_at DESC LIMIT 1",
            (callback.from_user.id, f"%{network}%")
        ) as cursor:
            transaction = await cursor.fetchone()
    
    if not transaction:
        await callback.answer(get_text("payment_not_found", user['language']), show_alert=True)
        return
    
    # Проверяем, не был ли баланс уже пополнен (защита от повторного пополнения)
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        async with conn.execute(
            "SELECT * FROM transactions WHERE user_id = ? AND type = 'deposit' AND status = 'completed' AND description LIKE ? AND ABS(amount - ?) < 0.01 ORDER BY created_at DESC LIMIT 1",
            (callback.from_user.id, f"%{network}%", amount)
        ) as cursor:
            existing = await cursor.fetchone()
    
    if existing:
        # Баланс уже был пополнен
        updated_user = await db.get_user(callback.from_user.id)
        text = get_text("balance_already_topped_up", user['language'], amount=amount, balance=updated_user['balance'])
        await callback.message.edit_text(text, parse_mode='HTML')
        await callback.answer(get_text("balance_already_topped_up_alert", user['language']), show_alert=True)
        await state.clear()
        return
    
    # Для статических кошельков CryptoCloud автоматически зачисляет средства
    # Здесь мы просто обновляем транзакцию и баланс
    # В реальности нужно настроить webhook от CryptoCloud для автоматического подтверждения
    
    # Пополняем баланс пользователя
    await db.update_user_balance(callback.from_user.id, amount)
    
    # Обновляем существующую pending транзакцию на completed
    async with aiosqlite.connect(db.db_path) as conn:
        await conn.execute(
            "UPDATE transactions SET status = 'completed' WHERE id = ?",
            (transaction['id'],)
        )
        await conn.commit()
    
    # Получаем обновленный баланс
    updated_user = await db.get_user(callback.from_user.id)
    
    # Получаем название сети из переводов
    network_names_dict = TRANSLATIONS.get(user['language'], TRANSLATIONS["ru"]).get("network_names", {})
    if isinstance(network_names_dict, dict):
        network_name = network_names_dict.get(network, network)
    else:
        network_names = {
            "TRC20": "TRC20 (Tron) - USDT",
            "TON": "TON (The Open Network) - USDT",
            "BEP20": "BEP20 (Binance Smart Chain) - USDT",
            "ETH": "ETH (Ethereum) - USDT"
        }
        network_name = network_names.get(network, network)
    
    text = get_text("balance_topped_up_success", user['language'], amount=amount, balance=updated_user['balance'])
    
    await callback.message.edit_text(text, parse_mode='HTML')
    await callback.answer(get_text("balance_topped_up_alert", user['language']), show_alert=True)
    logger.info(f"Payment request submitted for user {callback.from_user.id}: {amount:.2f} {network}")
    
    # Примечание: для автоматического подтверждения нужно настроить webhook от CryptoCloud
    # или использовать периодическую проверку транзакций через API


@dp.callback_query(F.data.startswith("coingate_paid_"))
async def process_coingate_paid(callback: CallbackQuery, state: FSMContext):
    """Проверка оплаты через CoinGate"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    # Извлекаем order_id из callback_data
    try:
        order_id = callback.data.split("_", 2)[2]
    except (ValueError, IndexError):
        await callback.answer("❌ Ошибка в данных платежа. Попробуйте начать пополнение заново.", show_alert=True)
        return
    
    user = await db.get_user(callback.from_user.id)
    
    # Пытаемся получить numeric_id из транзакции или state
    data = await state.get_data()
    numeric_id = data.get('coingate_id')
    
    # Если нет в state, пытаемся найти в транзакции
    if not numeric_id:
        async with aiosqlite.connect(db.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute(
                "SELECT description FROM transactions WHERE user_id = ? AND type = 'deposit' AND status = 'pending' AND description LIKE ? ORDER BY created_at DESC LIMIT 1",
                (callback.from_user.id, f"%coingate_order_id:{order_id}%")
            ) as cursor:
                transaction = await cursor.fetchone()
                if transaction:
                    # Извлекаем numeric_id из description
                    desc = transaction['description']
                    if 'coingate_id:' in desc:
                        try:
                            numeric_id = int(desc.split('coingate_id:')[1].split(')')[0])
                        except:
                            pass
    
    # Используем numeric_id для проверки, если есть, иначе order_id
    check_id = str(numeric_id) if numeric_id else order_id
    
    logger.info(f"Checking CoinGate payment for order_id: {order_id}, numeric_id: {numeric_id}")
    
    await callback.answer("⏳ Проверка платежа...")
    
    # Проверяем статус заказа
    order_status = await check_coingate_order_status(check_id)
    
    if not order_status.get('success'):
        await callback.answer(f"❌ Ошибка при проверке платежа: {order_status.get('error', 'Неизвестная ошибка')}", show_alert=True)
        return
    
    status = order_status.get('status', '').lower()
    amount = order_status.get('price_amount', 0)
    
    # Статусы CoinGate: new, pending, confirming, paid, invalid, expired, canceled, refunded
    if status == 'paid':
        # Проверяем, не был ли баланс уже пополнен (защита от повторного пополнения)
        async with aiosqlite.connect(db.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute(
                "SELECT * FROM transactions WHERE user_id = ? AND type = 'deposit' AND status = 'completed' AND description LIKE ? ORDER BY created_at DESC LIMIT 1",
                (callback.from_user.id, f"%coingate_order_id:{order_id}%")
            ) as cursor:
                existing = await cursor.fetchone()
        
        if existing:
            # Баланс уже был пополнен
            updated_user = await db.get_user(callback.from_user.id)
            text = (
                f"✅ <b>Баланс уже был пополнен ранее!</b>\n\n"
                f"💰 <b>Пополнено:</b> {amount:.2f}\n"
                f"💵 <b>Текущий баланс:</b> {updated_user['balance']:.2f}"
            )
            await callback.message.edit_text(text, parse_mode='HTML')
            await callback.answer("✅ Баланс уже был пополнен!", show_alert=True)
            await state.clear()
            return
        
        # Пополняем баланс пользователя
        await db.update_user_balance(callback.from_user.id, amount)
        
        # Обновляем транзакцию
        async with aiosqlite.connect(db.db_path) as conn:
            await conn.execute(
                "UPDATE transactions SET status = 'completed' WHERE user_id = ? AND type = 'deposit' AND status = 'pending' AND description LIKE ?",
                (callback.from_user.id, f"%coingate_order_id:{order_id}%")
            )
            await conn.commit()
        
        # Получаем обновленный баланс
        updated_user = await db.get_user(callback.from_user.id)
        
        text = (
            f"✅ <b>Баланс успешно пополнен!</b>\n\n"
            f"💰 <b>Пополнено:</b> {amount:.2f} USD\n"
            f"💵 <b>Текущий баланс:</b> {updated_user['balance']:.2f}\n\n"
            f"📝 <b>ID заказа:</b> <code>{order_id}</code>"
        )
        
        await callback.message.edit_text(text, parse_mode='HTML')
        await callback.answer("✅ Баланс пополнен!", show_alert=True)
        logger.info(f"Balance updated successfully for user {callback.from_user.id}: +{amount:.2f} via CoinGate")
        await state.clear()
    elif status in ['pending', 'confirming']:
        await callback.answer("⏳ Платеж обрабатывается. Попробуйте проверить через несколько минут.", show_alert=True)
    elif status == 'expired':
        await callback.answer("❌ Срок действия платежа истек. Создайте новый заказ.", show_alert=True)
        await state.clear()
    elif status == 'canceled':
        await callback.answer("❌ Платеж был отменен. Создайте новый заказ.", show_alert=True)
        await state.clear()
    else:
        await callback.answer(f"⏳ Статус платежа: {status}. Платеж еще не подтвержден.", show_alert=True)


@dp.callback_query(F.data == "withdraw")
async def withdraw(callback: CallbackQuery, state: FSMContext):
    """Вывод средств"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    await callback.message.edit_text(
        get_text("withdraw", user['language']),
        reply_markup=None,
        parse_mode='HTML'
    )
    await state.set_state(PaymentStates.waiting_withdraw_amount)


@dp.message(PaymentStates.waiting_withdraw_amount)
async def process_withdraw_amount(message: Message, state: FSMContext):
    """Обработка суммы вывода"""
    try:
        amount = float(message.text)
        user = await db.get_user(message.from_user.id)
        
        if amount < 100:
            await message.answer(get_text("min_withdrawal", user['language']))
            return
        
        if user['balance'] < amount:
            await message.answer(get_text("insufficient_balance", user['language'],
                                         balance=f"{user['balance']:.2f}", required=f"{amount:.2f}"), parse_mode='HTML')
            return
        
        # Создаём заявку на вывод
        transaction_desc = get_text("transaction_withdrawal", user['language'])
        await db.add_transaction(message.from_user.id, "withdrawal", amount, transaction_desc, "pending")
        await db.update_user_balance(message.from_user.id, -amount)
        
        await message.answer(
            get_text("withdrawal_request_created", user['language'], amount=amount),
            parse_mode='HTML'
        )
        await state.clear()
    except ValueError:
        user = await db.get_user(message.from_user.id)
        await message.answer(get_text("enter_correct_amount", user['language']))


@dp.callback_query(F.data == "exchange_ref")
async def exchange_ref_balance(callback: CallbackQuery):
    """Обмен реферального баланса"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    if user['ref_balance'] <= 0:
        await callback.answer(get_text("no_ref_balance", user['language']), show_alert=True)
        return
    
    await callback.message.edit_text(
        get_text("exchange_ref", user['language'], ref_balance=f"{user['ref_balance']:.2f}"),
        reply_markup=get_exchange_keyboard(user['ref_balance'], user['language']),
        parse_mode='HTML'
    )


@dp.callback_query(F.data == "exchange_own")
async def exchange_own_amount(callback: CallbackQuery, state: FSMContext):
    """Обмен своего значения"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    await callback.message.edit_text(
        get_text("enter_exchange_amount", user['language'], max_amount=f"{user['ref_balance']:.2f}"),
        reply_markup=None,
        parse_mode='HTML'
    )
    await state.set_state(PaymentStates.waiting_exchange_amount)


@dp.callback_query(F.data.startswith("exchange_all_"))
async def exchange_all_amount(callback: CallbackQuery):
    """Обмен всей суммы"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    amount = float(callback.data.split("_")[2])
    user = await db.get_user(callback.from_user.id)
    
    if await db.exchange_ref_balance(callback.from_user.id, amount):
        transaction_desc = get_text("transaction_ref_exchange", user['language'])
        await db.add_transaction(callback.from_user.id, "ref_exchange", amount, transaction_desc)
        await callback.message.edit_text(
            get_text("exchange_success", user['language'], amount=f"{amount:.2f}"),
            parse_mode='HTML'
        )
    else:
        await callback.answer(get_text("exchange_error", user['language']), show_alert=True)


@dp.message(PaymentStates.waiting_exchange_amount)
async def process_exchange_amount(message: Message, state: FSMContext):
    """Обработка суммы обмена"""
    try:
        amount = float(message.text)
        user = await db.get_user(message.from_user.id)
        
        if amount <= 0 or amount > user['ref_balance']:
            await message.answer(get_text("enter_amount_range", user['language'], max_amount=f"{user['ref_balance']:.2f}"), parse_mode='HTML')
            return
        
        if await db.exchange_ref_balance(message.from_user.id, amount):
            transaction_desc = get_text("transaction_ref_exchange", user['language'])
            await db.add_transaction(message.from_user.id, "ref_exchange", amount, transaction_desc)
            await message.answer(get_text("exchange_success", user['language'], amount=f"{amount:.2f}"), parse_mode='HTML')
        else:
            await message.answer(get_text("exchange_error", user['language']), parse_mode='HTML')
        
        await state.clear()
    except ValueError:
        user = await db.get_user(message.from_user.id)
        await message.answer(get_text("enter_correct_amount", user['language']))


@dp.callback_query(F.data == "referral")
async def show_referral(callback: CallbackQuery):
    """Показать реферальную программу"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    user = await db.get_user(callback.from_user.id)
    stats = await db.get_ref_stats(callback.from_user.id)
    
    bot_info = await bot.get_me()
    referral_text = get_text("referral", user['language'],
                           total_refs=stats['total_refs'],
                           bought_count=stats['bought_count'],
                           total_bought=f"{stats['total_bought']:.2f}",
                           total_earned=f"{stats['total_earned']:.2f}",
                           month_earned=f"{stats['month_earned']:.2f}",
                           bot_username=bot_info.username,
                           user_id=callback.from_user.id)
    
    await callback.message.edit_text(referral_text, reply_markup=get_referral_keyboard(user['language']), parse_mode='HTML')


@dp.callback_query(F.data == "change_lang")
async def change_language(callback: CallbackQuery):
    """Смена языка"""
    await callback.message.edit_text(
        get_text("start", "ru"),
        reply_markup=get_language_keyboard()
    )


@dp.message(F.text.in_(["🔐 Стиллер", "🔐 Stealer"]))
async def show_stealer(message: Message, state: FSMContext):
    """Показать информацию о стиллере"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    description = get_text("stealer_description", user['language'])
    
    stealer_text = get_text("stealer", user['language'], description=description)
    await send_and_delete_previous(message, state, stealer_text, main_keyboard=get_main_keyboard(user['language']), parse_mode='HTML')


def calculate_session_price(quantity: int) -> float:
    """Расчет цены за сессии в зависимости от количества"""
    if 1 <= quantity <= 9:
        return 11.5
    elif 10 <= quantity <= 20:
        return 11.0
    elif 21 <= quantity <= 40:
        return 10.5
    elif quantity >= 50:
        return 10.0
    else:
        return 11.5  # По умолчанию


def generate_session_string() -> str:
    """Генерация строки сессии в нужном формате"""
    # Формат: 3:1763132067.5.0.1763132067276:KurQsg:73e3.1.2:1|943589728.-1.2.3:1763132067|3:11391881.471605.fLUZQ2UrloP_9pP-pM73kDhzPkM
    # Структура: 3:timestamp1.timestamp2.timestamp3:random_str1:random_str2.random_str3.random_str4:1|random_num1.-1.2.3:timestamp4|3:random_num2.random_num3.random_str5
    
    # Генерируем случайные числа и строки, сохраняя структуру
    timestamp1 = random.randint(1000000000, 9999999999)
    timestamp2 = random.randint(1, 9)
    timestamp3 = random.randint(0, 9)
    timestamp4 = random.randint(1000000000000, 9999999999999)
    timestamp5 = random.randint(1000000000, 9999999999)
    
    # Случайные строки (буквы и цифры)
    random_str1 = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
    random_str2 = ''.join(random.choices(string.ascii_letters + string.digits, k=4))
    random_str3 = ''.join(random.choices(string.ascii_letters + string.digits, k=1))
    random_str4 = ''.join(random.choices(string.ascii_letters + string.digits, k=1))
    random_str5 = ''.join(random.choices(string.ascii_letters + string.digits, k=random.randint(20, 30)))
    
    random_num1 = random.randint(100000000, 999999999)
    random_num2 = random.randint(10000000, 99999999)
    random_num3 = random.randint(100000, 999999)
    
    # Собираем строку сессии
    session_str = f"3:{timestamp1}.{timestamp2}.{timestamp3}.{timestamp4}:{random_str1}:{random_str2}.{random_str3}.{random_str4}:1|{random_num1}.-1.2.3:{timestamp5}|3:{random_num2}.{random_num3}.{random_str5}"
    
    return session_str


async def create_session_files(quantity: int) -> str:
    """Создание файлов с сессиями. Возвращает путь к файлу"""
    if quantity == 1:
        # Создаем один .session файл
        session_content = generate_session_string()
        filename = f"{random.randint(100000, 999999999)}.session"
        filepath = os.path.join(tempfile.gettempdir(), filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(session_content)
        
        return filepath
    else:
        # Создаем архив с несколькими сессиями
        zip_filename = f"{random.randint(100000, 999999999)}.zip"
        zip_filepath = os.path.join(tempfile.gettempdir(), zip_filename)
        
        with zipfile.ZipFile(zip_filepath, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for i in range(quantity):
                session_content = generate_session_string()
                session_filename = f"{random.randint(100000, 999999999)}.session"
                zipf.writestr(session_filename, session_content)
        
        return zip_filepath


@dp.message(F.text.in_(["📱 Сессии", "📱 Sessions", "📱 Sesiones", "📱 الجلسات"]))
async def show_sessions(message: Message, state: FSMContext):
    """Показать сессии"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    
    # Информация о ценах
    sessions_text = get_text("sessions", user['language']) + "\n\n"
    sessions_text += "💰 <b>Цены:</b>\n"
    sessions_text += "• 1-9 сессий: <b>11.5$</b> за штуку\n"
    sessions_text += "• 10-20 сессий: <b>11$</b> за штуку\n"
    sessions_text += "• 21-40 сессий: <b>10.5$</b> за штуку\n"
    sessions_text += "• 50+ сессий: <b>10$</b> за штуку\n\n"
    sessions_text += "<i>Выберите количество сессий:</i>"
    
    await send_and_delete_previous(
        message, state, sessions_text,
        reply_markup=get_session_quantity_keyboard(user['language']),
        parse_mode='HTML'
    )


@dp.message(F.text.in_(["❓ FAQ", "❓ Preguntas Frecuentes", "❓ الأسئلة الشائعة"]))
async def show_faq(message: Message, state: FSMContext):
    """Показать FAQ"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    await send_and_delete_previous(message, state, get_text("faq", user['language']), main_keyboard=get_main_keyboard(user['language']), parse_mode='HTML')


@dp.message(F.text.in_(["💬 Поддержка", "💬 Support", "💬 Soporte", "💬 الدعم"]))
async def show_support(message: Message, state: FSMContext):
    """Показать поддержку"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    user = await db.get_user(message.from_user.id)
    await send_and_delete_previous(message, state, get_text("support", user['language']), main_keyboard=get_main_keyboard(user['language']), parse_mode='HTML')


@dp.callback_query(F.data.startswith("buy_account_"))
async def buy_account(callback: CallbackQuery):
    """Покупка аккаунта"""
    async def send_alert(text):
        await callback.answer(text, show_alert=True)
    
    if not await check_user_access(callback.from_user.id, send_func=send_alert):
        return
    
    product_id = int(callback.data.split("_")[2])
    
    # Получаем продукт
    products = await db.get_products()
    product = next((p for p in products if p['id'] == product_id), None)
    
    if not product:
        user = await db.get_user(callback.from_user.id)
        await callback.answer(get_text("product_not_found", user['language']), show_alert=True)
        return
    
    # Получаем актуальные данные пользователя
    user = await db.get_user(callback.from_user.id)
    
    if user['balance'] < product['price']:
        # Показываем кнопку пополнить баланс
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text=get_text("top_up_balance", user['language']), callback_data="deposit")
        ]])
        
        await callback.message.edit_text(
            get_text("insufficient_balance", user['language'],
                    balance=f"{user['balance']:.2f}", required=f"{product['price']:.2f}"),
            reply_markup=keyboard,
            parse_mode='HTML'
        )
        await callback.answer()
        return
    
    # Покупка
    await db.update_user_balance(callback.from_user.id, -product['price'])
    await db.add_purchase(callback.from_user.id, product['type'], product_id, product['price'])
    transaction_desc = get_text("transaction_purchase", user['language'], product_name=product['name'])
    await db.add_transaction(callback.from_user.id, "purchase", product['price'], transaction_desc)
    
    # Начисление рефералу
    if user.get('referrer_id'):
        ref_commission = product['price'] * 0.1  # 10% комиссия рефералу
        await db.update_user_ref_balance(user['referrer_id'], ref_commission)
        transaction_desc_ref = get_text("transaction_ref_earn", user['language'], product_name=product['name'])
        await db.add_transaction(user['referrer_id'], "ref_earn", ref_commission, transaction_desc_ref)
    
    await callback.answer(get_text("account_bought", user['language']), show_alert=True)
    await callback.message.delete()


@dp.callback_query(F.data.startswith("session_qty_"))
async def process_session_quantity(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора количества сессий"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    user = await db.get_user(callback.from_user.id)
    
    if callback.data == "session_qty_custom":
        # Запрашиваем свое количество
        await callback.message.edit_text(
            get_text("enter_session_quantity", user['language']),
            reply_markup=None,
            parse_mode='HTML'
        )
        await state.set_state(PaymentStates.waiting_session_quantity)
        await callback.answer()
        return
    
    # Извлекаем количество из callback_data
    try:
        quantity = int(callback.data.split("_")[2])
    except (ValueError, IndexError):
        await callback.answer(get_text("invalid_quantity", user['language']), show_alert=True)
        return
    
    # Рассчитываем цену
    price_per_session = calculate_session_price(quantity)
    total_price = price_per_session * quantity
    
    # Показываем подтверждение
    await show_session_confirmation(callback, user, quantity, price_per_session, total_price, state)


@dp.message(PaymentStates.waiting_session_quantity)
async def process_custom_session_quantity(message: Message, state: FSMContext):
    """Обработка ввода своего количества сессий"""
    if not await check_user_access(message.from_user.id, send_func=message.answer):
        return
    
    try:
        quantity = int(message.text)
        if quantity <= 0:
            user = await db.get_user(message.from_user.id)
            await message.answer(get_text("invalid_quantity", user['language']))
            return
    except ValueError:
        user = await db.get_user(message.from_user.id)
        await message.answer(get_text("invalid_quantity", user['language']))
        return
    
    user = await db.get_user(message.from_user.id)
    
    # Рассчитываем цену
    price_per_session = calculate_session_price(quantity)
    total_price = price_per_session * quantity
    
    # Создаем временное сообщение для подтверждения
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=get_text("confirm_purchase", user['language']), callback_data=f"confirm_session_{quantity}"))
    builder.add(InlineKeyboardButton(text=get_text("cancel", user['language']), callback_data="cancel_session"))
    builder.adjust(1, 1)
    
    confirmation_text = (
        f"📱 <b>Подтверждение покупки</b>\n\n"
        f"📊 <b>Количество сессий:</b> {quantity}\n"
        f"💰 <b>Цена за штуку:</b> {price_per_session:.2f}$\n"
        f"💵 <b>Итого:</b> {total_price:.2f}$\n\n"
    )
    
    if user['balance'] < total_price:
        confirmation_text += (
            f"❌ <b>Недостаточно средств!</b>\n\n"
            f"💵 <b>Ваш баланс:</b> {user['balance']:.2f}$\n"
            f"💰 <b>Требуется:</b> {total_price:.2f}$\n\n"
            f"Пополните баланс для продолжения."
        )
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(text=get_text("top_up_balance", user['language']), callback_data="deposit"))
        builder.add(InlineKeyboardButton(text=get_text("cancel", user['language']), callback_data="cancel_session"))
        builder.adjust(1, 1)
    else:
        confirmation_text += "✅ Подтвердите покупку:"
    
    await message.answer(confirmation_text, reply_markup=builder.as_markup(), parse_mode='HTML')
    await state.clear()


async def show_session_confirmation(callback: CallbackQuery, user: dict, quantity: int, price_per_session: float, total_price: float, state: FSMContext):
    """Показать подтверждение покупки сессий"""
    builder = InlineKeyboardBuilder()
    
    confirmation_text = (
        f"📱 <b>Подтверждение покупки</b>\n\n"
        f"📊 <b>Количество сессий:</b> {quantity}\n"
        f"💰 <b>Цена за штуку:</b> {price_per_session:.2f}$\n"
        f"💵 <b>Итого:</b> {total_price:.2f}$\n\n"
    )
    
    if user['balance'] < total_price:
        confirmation_text += (
            f"❌ <b>Недостаточно средств!</b>\n\n"
            f"💵 <b>Ваш баланс:</b> {user['balance']:.2f}$\n"
            f"💰 <b>Требуется:</b> {total_price:.2f}$\n\n"
            f"Пополните баланс для продолжения."
        )
        builder.add(InlineKeyboardButton(text=get_text("top_up_balance", user['language']), callback_data="deposit"))
        builder.add(InlineKeyboardButton(text=get_text("cancel", user['language']), callback_data="cancel_session"))
    else:
        confirmation_text += "✅ Подтвердите покупку:"
        builder.add(InlineKeyboardButton(text=get_text("confirm_purchase", user['language']), callback_data=f"confirm_session_{quantity}"))
        builder.add(InlineKeyboardButton(text=get_text("cancel", user['language']), callback_data="cancel_session"))
    
    builder.adjust(1, 1)
    await callback.message.edit_text(confirmation_text, reply_markup=builder.as_markup(), parse_mode='HTML')
    await callback.answer()
    await state.clear()


@dp.callback_query(F.data.startswith("confirm_session_"))
async def confirm_session_purchase(callback: CallbackQuery, state: FSMContext):
    """Подтверждение и обработка покупки сессий"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    try:
        quantity = int(callback.data.split("_")[2])
    except (ValueError, IndexError):
        user = await db.get_user(callback.from_user.id)
        await callback.answer(get_text("invalid_quantity", user['language']), show_alert=True)
        return
    
    user = await db.get_user(callback.from_user.id)
    
    # Рассчитываем цену
    price_per_session = calculate_session_price(quantity)
    total_price = price_per_session * quantity
    
    # Проверяем баланс
    if user['balance'] < total_price:
        await callback.answer(get_text("insufficient_balance", user['language'], 
                                      balance=f"{user['balance']:.2f}", required=f"{total_price:.2f}"), show_alert=True)
        return
    
    await callback.answer("⏳ Создание сессий...", show_alert=False)
    
    try:
        # Создаем файлы с сессиями
        filepath = await create_session_files(quantity)
        
        # Списываем баланс
        await db.update_user_balance(callback.from_user.id, -total_price)
        
        # Добавляем транзакцию
        transaction_desc = f"Покупка {quantity} сессий"
        await db.add_transaction(callback.from_user.id, "purchase", total_price, transaction_desc)
        
        # Отправляем файл
        file = FSInputFile(filepath)
        file_ext = ".session" if quantity == 1 else ".zip"
        
        await callback.message.delete()
        await callback.message.answer_document(
            document=file,
            caption=f"✅ <b>Покупка успешно завершена!</b>\n\n"
                   f"📊 <b>Количество сессий:</b> {quantity}\n"
                   f"💵 <b>Списано:</b> {total_price:.2f}$\n"
                   f"💰 <b>Остаток баланса:</b> {user['balance'] - total_price:.2f}$",
            parse_mode='HTML'
        )
        
        # Удаляем временный файл
        try:
            os.remove(filepath)
        except:
            pass
        
    except Exception as e:
        logger.error(f"Error creating session files: {e}", exc_info=True)
        await callback.message.edit_text(
            f"❌ <b>Ошибка при создании сессий</b>\n\n"
            f"Попробуйте позже или обратитесь в поддержку.",
            parse_mode='HTML'
        )


@dp.callback_query(F.data == "cancel_session")
async def cancel_session_purchase(callback: CallbackQuery, state: FSMContext):
    """Отмена покупки сессий"""
    if not await check_user_access(callback.from_user.id, send_func=callback.message.answer):
        return
    
    user = await db.get_user(callback.from_user.id)
    await callback.message.delete()
    await callback.answer("❌ Покупка отменена", show_alert=True)
    await state.clear()
    
    # Показываем меню сессий снова
    sessions_text = get_text("sessions", user['language']) + "\n\n"
    sessions_text += "💰 <b>Цены:</b>\n"
    sessions_text += "• 1-9 сессий: <b>11.5$</b> за штуку\n"
    sessions_text += "• 10-20 сессий: <b>11$</b> за штуку\n"
    sessions_text += "• 21-40 сессий: <b>10.5$</b> за штуку\n"
    sessions_text += "• 50+ сессий: <b>10$</b> за штуку\n\n"
    sessions_text += "<i>Выберите количество сессий:</i>"
    
    await callback.message.answer(
        sessions_text,
        reply_markup=get_session_quantity_keyboard(user['language']),
        parse_mode='HTML'
    )


# Админ-панель
@dp.message(Command("admin"))
async def admin_panel(message: Message, state: FSMContext):
    """Админ-панель"""
    if message.from_user.id not in ADMIN_IDS:
        return
    
    user = await db.get_user(message.from_user.id)
    await send_and_delete_previous(
        message, state,
        get_text("admin_panel", user['language']),
        reply_markup=get_admin_keyboard(user['language'])
    )
    
    # Удаляем сообщение пользователя
    try:
        await bot.delete_message(message.chat.id, message.message_id)
    except:
        pass


@dp.callback_query(F.data == "back_to_profile")
async def back_to_profile(callback: CallbackQuery):
    """Вернуться в профиль"""
    user = await db.get_user(callback.from_user.id)
    if user['username']:
        username = f"<code>@{user['username']}</code>"
    else:
        username = get_text("username_not_set", user['language'])
    
    profile_text = get_text("profile", user['language'],
                          username=username,
                          user_id=user['user_id'],
                          accounts_bought=user['accounts_bought'],
                          balance=f"{user['balance']:.2f}",
                          ref_count=user['ref_count'],
                          ref_balance=f"{user['ref_balance']:.2f}")
    
    await callback.message.edit_text(profile_text, reply_markup=get_profile_keyboard(user['language']), parse_mode='HTML')


@dp.callback_query(F.data == "back_to_wallet")
async def back_to_wallet(callback: CallbackQuery):
    """Вернуться в кошелёк"""
    await show_wallet(callback)


@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    """Вернуться в главное меню"""
    user = await db.get_user(callback.from_user.id)
    welcome_text = get_text("welcome_back", user['language'])
    # НЕ удаляем текущее сообщение - меню должны оставаться видимыми
    # Отправляем новое сообщение с ReplyKeyboard
    sent_message = await bot.send_message(
        callback.from_user.id,
        welcome_text,
        reply_markup=get_main_keyboard(user['language']),
        parse_mode='HTML'
    )
    await state.update_data(last_bot_message_id=sent_message.message_id)


# Админ обработчики
@dp.callback_query(F.data == "admin_prices")
async def admin_prices_menu(callback: CallbackQuery, state: FSMContext):
    """Меню изменения цен"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    products = await db.get_products()
    if not products:
        await callback.answer("Нет продуктов", show_alert=True)
        return
    
    text = "💰 Изменение цен\n\nВыберите продукт:\n"
    builder = InlineKeyboardBuilder()
    for product in products:
        text += f"• {product['name']} - {product['price']:.2f} ₽\n"
        builder.add(InlineKeyboardButton(
            text=f"{product['name']} - {product['price']:.2f} ₽",
            callback_data=f"admin_set_price_{product['id']}"
        ))
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_admin"))
    
    await callback.message.edit_text(text, reply_markup=builder.as_markup())


@dp.callback_query(F.data.startswith("admin_set_price_"))
async def admin_set_price(callback: CallbackQuery, state: FSMContext):
    """Установка новой цены"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    product_id = int(callback.data.split("_")[3])
    products = await db.get_products()
    product = next((p for p in products if p['id'] == product_id), None)
    
    if not product:
        await callback.answer("Продукт не найден", show_alert=True)
        return
    
    await state.update_data(product_id=product_id)
    await callback.message.edit_text(f"Введите новую цену для {product['name']}:")
    await state.set_state(AdminStates.waiting_price)


@dp.message(AdminStates.waiting_price)
async def admin_price_set(message: Message, state: FSMContext):
    """Установка цены"""
    try:
        price = float(message.text)
        data = await state.get_data()
        product_id = data['product_id']
        
        async with aiosqlite.connect(db.db_path) as conn:
            await conn.execute("UPDATE products SET price = ? WHERE id = ?", (price, product_id))
            await conn.commit()
        
        await message.answer(f"✅ Цена обновлена: {price:.2f} ₽")
        await state.clear()
    except ValueError:
        await message.answer("❌ Введите корректную цену")


@dp.callback_query(F.data == "admin_discounts")
async def admin_discounts_menu(callback: CallbackQuery):
    """Меню скидок"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    await callback.message.edit_text(
        "🎫 Управление скидками\n\nФункция в разработке",
        reply_markup=InlineKeyboardBuilder().add(
            InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_admin")
        ).as_markup()
    )


@dp.callback_query(F.data == "admin_balance")
async def admin_balance_menu(callback: CallbackQuery, state: FSMContext):
    """Меню управления балансами"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    await callback.message.edit_text(
        "💵 Управление балансами\n\nВведите ID пользователя:",
        reply_markup=None
    )
    await state.set_state(AdminStates.waiting_balance_user)


@dp.message(AdminStates.waiting_balance_user)
async def admin_balance_user(message: Message, state: FSMContext):
    """Получение ID пользователя для изменения баланса"""
    try:
        user_id = int(message.text)
        user = await db.get_user(user_id)
        if not user:
            await message.answer("❌ Пользователь не найден")
            return
        
        await state.update_data(target_user_id=user_id)
        await message.answer(
            f"Пользователь: @{user['username'] or 'Не указан'}\n"
            f"Текущий баланс: {user['balance']:.2f} ₽\n"
            f"Реферальный баланс: {user['ref_balance']:.2f} ₽\n\n"
            f"Введите новую сумму основного баланса:"
        )
        await state.set_state(AdminStates.waiting_balance_amount)
    except ValueError:
        await message.answer("❌ Введите корректный ID")


@dp.message(AdminStates.waiting_balance_amount)
async def admin_balance_amount(message: Message, state: FSMContext):
    """Установка нового баланса"""
    try:
        amount = float(message.text)
        data = await state.get_data()
        user_id = data['target_user_id']
        
        user = await db.get_user(user_id)
        old_balance = user['balance']
        
        # Устанавливаем новый баланс
        async with aiosqlite.connect(db.db_path) as conn:
            await conn.execute("UPDATE users SET balance = ? WHERE user_id = ?", (amount, user_id))
            await conn.commit()
        
        await db.add_transaction(user_id, "deposit", amount - old_balance, "Изменение баланса администратором")
        
        await message.answer(f"✅ Баланс пользователя {user_id} установлен: {amount:.2f} ₽")
        await state.clear()
    except ValueError:
        await message.answer("❌ Введите корректную сумму")


@dp.callback_query(F.data == "admin_bans")
async def admin_bans_menu(callback: CallbackQuery, state: FSMContext):
    """Меню управления банами"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    await callback.message.edit_text(
        "🚫 Управление банами\n\nВведите ID пользователя для бана:",
        reply_markup=None
    )
    await state.set_state(AdminStates.waiting_ban_user)


@dp.message(AdminStates.waiting_ban_user)
async def admin_ban_user(message: Message, state: FSMContext):
    """Получение ID пользователя для бана"""
    try:
        user_id = int(message.text)
        user = await db.get_user(user_id)
        if not user:
            await message.answer("❌ Пользователь не найден")
            return
        
        await state.update_data(target_user_id=user_id)
        await message.answer(
            f"Пользователь: @{user['username'] or 'Не указан'}\n\n"
            f"Введите причину бана (или 'unban' для разбана):"
        )
        await state.set_state(AdminStates.waiting_ban_reason)
    except ValueError:
        await message.answer("❌ Введите корректный ID")


@dp.message(AdminStates.waiting_ban_reason)
async def admin_ban_reason(message: Message, state: FSMContext):
    """Установка бана"""
    data = await state.get_data()
    user_id = data['target_user_id']
    reason = message.text
    
    if reason.lower() == "unban":
        await db.unban_user(user_id)
        await message.answer(f"✅ Пользователь {user_id} разбанен")
    else:
        await db.ban_user(user_id, reason=reason)
        await message.answer(f"✅ Пользователь {user_id} забанен\nПричина: {reason}")
    
    await state.clear()


@dp.callback_query(F.data == "admin_broadcasts")
async def admin_broadcasts_menu(callback: CallbackQuery):
    """Меню бродкастов"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="📢 Создать бродкаст", callback_data="create_broadcast"))
    builder.add(InlineKeyboardButton(text="📋 Список бродкастов", callback_data="list_broadcasts"))
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_admin"))
    
    await callback.message.edit_text(
        "📢 Управление бродкастами",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "create_broadcast")
async def create_broadcast(callback: CallbackQuery, state: FSMContext):
    """Создание бродкаста"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    await callback.message.edit_text("Введите текст бродкаста (можно с фото):")
    await state.set_state(AdminStates.waiting_broadcast)


@dp.message(AdminStates.waiting_broadcast)
async def process_broadcast(message: Message, state: FSMContext):
    """Обработка бродкаста"""
    text = message.text or message.caption or ""
    photo_id = None
    
    if message.photo:
        photo_id = message.photo[-1].file_id
    
    # Сохраняем бродкаст в БД
    async with aiosqlite.connect(db.db_path) as conn:
        await conn.execute(
            "INSERT INTO broadcasts (text, photo_path, is_active) VALUES (?, ?, 1)",
            (text, photo_id)
        )
        await conn.commit()
    
    # Отправляем всем пользователям
    async with aiosqlite.connect(db.db_path) as conn:
        async with conn.execute("SELECT user_id FROM users WHERE is_banned = 0 AND is_shadow_banned = 0") as cursor:
            users = await cursor.fetchall()
    
    sent = 0
    for (user_id,) in users:
        try:
            if photo_id:
                await bot.send_photo(user_id, photo_id, caption=text)
            else:
                await bot.send_message(user_id, text)
            sent += 1
        except:
            pass
    
    await message.answer(f"✅ Бродкаст отправлен {sent} пользователям")
    await state.clear()


@dp.callback_query(F.data == "back_to_admin")
async def back_to_admin(callback: CallbackQuery):
    """Вернуться в админ-панель"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    user = await db.get_user(callback.from_user.id)
    await callback.message.edit_text(
        get_text("admin_panel", user['language']),
        reply_markup=get_admin_keyboard(user['language'])
    )


@dp.callback_query(F.data == "admin_history")
async def admin_history(callback: CallbackQuery):
    """История транзакций"""
    if callback.from_user.id not in ADMIN_IDS:
        return
    
    # Получаем последние транзакции
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        async with conn.execute("""
            SELECT t.*, u.username 
            FROM transactions t 
            LEFT JOIN users u ON t.user_id = u.user_id 
            ORDER BY t.created_at DESC 
            LIMIT 20
        """) as cursor:
            transactions = await cursor.fetchall()
    
    if not transactions:
        await callback.answer("История пуста", show_alert=True)
        return
    
    history_text = "📜 Последние транзакции:\n\n"
    for t in transactions:
        history_text += f"👤 @{t['username'] or 'Неизвестно'}\n"
        history_text += f"💰 {t['type']}: {t['amount']:.2f} ₽\n"
        history_text += f"📅 {t['created_at']}\n\n"
    
    await callback.message.edit_text(history_text[:4000])


async def main():
    """Главная функция"""
    await db.init_db()
    
    # Добавляем админов в БД
    for admin_id in ADMIN_IDS:
        async with aiosqlite.connect(db.db_path) as conn:
            await conn.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (admin_id,))
            await conn.commit()
    
    logger.info("Бот запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

