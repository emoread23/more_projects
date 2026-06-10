import logging
import os
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters import Command
from aiogram.types.input_file import FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
import random
import string
import requests

API_TOKEN = '7687117992:AAGkcpvvqLSUaVm-e3rRgF0tBiYL-4VImLY'

CRYPTOBOT_API_TOKEN = '428034:AABLFyGwuX31Ie2mGYbxwNUqD572GKVMgDy'
CRYPTOBOT_API_URL = 'https://pay.crypt.bot/api/'

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

def get_main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text='⚡️ Информация', callback_data='info')
    builder.button(text='🛍 Каталог', callback_data='catalog')
    builder.button(text='📎 Реферальная система', callback_data='referral')
    builder.button(text='💬 Обратная связь', callback_data='feedback')
    builder.adjust(1, 2, 1)
    return builder.as_markup()

def get_catalog_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text='Flux', callback_data='token_flux')
    builder.button(text='Spark', callback_data='token_spark')
    builder.button(text='Auto', callback_data='token_auto')
    builder.button(text='Ploria', callback_data='token_ploria')
    builder.adjust(2, 2)
    builder.button(text='⬅️ Назад', callback_data='back_main')
    builder.adjust(2, 2, 1)
    return builder.as_markup()

def get_feedback_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text='⬅️ Назад', callback_data='back_main')
    builder.adjust(1)
    return builder.as_markup()

# --- FSM States ---
class OrderStates(StatesGroup):
    waiting_for_quantity = State()
    waiting_for_payment_method = State()

# --- Token prices ---
TOKEN_PRICES = {
    'Flux': 12,
    'Spark': 10,
    'Auto': 8,
    'Ploria': 15
}

# --- Payment menu ---
def get_payment_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text='Криптоперевод', callback_data='pay_crypto')
    builder.button(text='СБП | Карта РФ/UA', callback_data='pay_card')
    builder.button(text='CryptoBot (Автовыдача)', callback_data='pay_cryptobot')
    builder.adjust(1)
    return builder.as_markup()

# Вспомогательная функция для удаления сообщений
async def safe_delete_message(message):
    try:
        await message.delete()
    except Exception:
        pass

def generate_tokens(count):
    tokens = []
    for _ in range(count):
        # Format: #code(5 random digits)=(3 random uppercase letters)(5 random digits).(5 random lowercase letters)(3 random digits)
        code_part = ''.join(random.choices(string.ascii_uppercase, k=3)) + str(random.randint(10000, 99999))
        suffix_part = ''.join(random.choices(string.ascii_lowercase, k=5)) + str(random.randint(100, 999))
        token = f'#code{random.randint(10000, 99999)}={code_part}.{suffix_part}'
        tokens.append(token)
    return tokens

@dp.message(Command('start'))
async def send_welcome(message: types.Message):
    photo_path = os.path.join(os.path.dirname(__file__), 'photo.jpg')
    welcome_text = (
        'Добро пожаловать в Issuance! ✨\n\n'
        'Здесь вы можете ознакомиться с нашим каталогом токенов или связаться с поддержкой.\n\n'
        '<i>Пожалуйста, выберите действие с помощью кнопок ниже. 🎲</i>\n\n'
    )
    await message.answer_photo(FSInputFile(photo_path), caption=welcome_text, reply_markup=get_main_menu(), parse_mode='HTML')

@dp.callback_query(lambda c: c.data == 'catalog')
async def process_catalog(callback_query: types.CallbackQuery):
    msg = callback_query.message
    if not msg or not hasattr(msg, 'chat'):
        await callback_query.answer()
        return
    await safe_delete_message(msg)
    photo_path = os.path.join(os.path.dirname(__file__), 'photo.jpg')
    await bot.send_photo(
        chat_id=msg.chat.id,
        photo=FSInputFile(photo_path),
        caption='Выберите токен:',
        reply_markup=get_catalog_menu()
    )
    await callback_query.answer()

@dp.callback_query(lambda c: c.data == 'feedback')
async def process_feedback(callback_query: types.CallbackQuery):
    msg = callback_query.message
    if not msg or not hasattr(msg, 'chat'):
        await callback_query.answer()
        return
    await safe_delete_message(msg)
    text = 'По всем вопросам обращайтесь к @ofgeks. Мы всегда рады помочь!'
    photo_path = os.path.join(os.path.dirname(__file__), 'photo.jpg')
    await bot.send_photo(
        chat_id=msg.chat.id,
        photo=FSInputFile(photo_path),
        caption=text,
        reply_markup=get_feedback_menu()
    )
    await callback_query.answer()

@dp.callback_query(lambda c: c.data == 'info')
async def process_info(callback_query: types.CallbackQuery):
    msg = callback_query.message
    if not msg or not hasattr(msg, 'chat'):
        await callback_query.answer()
        return
    await safe_delete_message(msg)
    photo_path = os.path.join(os.path.dirname(__file__), 'photo.jpg')
    text = (
        '🔍 <b> Хочешь убедиться в нашей надежности?</b>\n'
        '📢 Присоединяйся к нашему официальному каналу:\n'
        '👉 <b><a href="https://t.me/issuanceshop">Подписаться</a></b>\n\n'
        '<b>Здесь ты найдешь: </b>\n'
        '✅ Акции и конкурсы с крутыми призами\n'
        '✅ Свежие анонсы обновлений и спецпредложений\n\n'
        '<b>Подпишись сейчас – не упусти выгоду! 🎁</b>'
    )
    builder = InlineKeyboardBuilder()
    builder.button(text='Канал', url='https://t.me/issuanceshop')
    builder.button(text='⬅️ Назад', callback_data='back_main')
    builder.adjust(1, 1)
    await bot.send_photo(
        chat_id=msg.chat.id,
        photo=FSInputFile(photo_path),
        caption=text,
        parse_mode='HTML',
        reply_markup=builder.as_markup()
    )
    await callback_query.answer()

@dp.callback_query(lambda c: c.data == 'referral')
async def process_referral(callback_query: types.CallbackQuery):
    msg = callback_query.message
    if not msg or not hasattr(msg, 'chat'):
        await callback_query.answer()
        return
    await safe_delete_message(msg)
    photo_path = os.path.join(os.path.dirname(__file__), 'photo.jpg')
    text = (
        '🚀 <b>Хочешь стабильный заработок? Команда Issuance готова помочь!</b>\n\n'
        'Привет, друг! Мы предлагаем тебе выгодную возможность зарабатывать вместе с нами.\n\n'
        '<b>Как это работает?</b>\n\n'
        '• Ты приглашаешь новых клиентов, а мы платим тебе за каждого из них.\n'
        '• Твоё вознаграждение — 15% от суммы закупок твоего реферала.\n'
        '• Выплаты происходят аккаунтами, а не пустыми обещаниями.\n\n'
        '<b>Что нужно?</b>\n\n'
        'Чтобы начать приглашать рефералов, твои личные закупки должны превысить $50.\n\n'
        '<b>Готов начать?</b>\n\n'
        'Наш менеджер по трафику поможет тебе разобраться во всех деталях:\n'
        '👉 <b><a href="https://t.me/ofgeks">Написать менеджеру</a></b>\n\n'
        '<b>Важно:</b> Уважай время нашего специалиста — обращайся только по делу.'
    )
    builder = InlineKeyboardBuilder()
    builder.button(text='⬅️ Назад', callback_data='back_main')
    builder.adjust(1)
    await bot.send_photo(
        chat_id=msg.chat.id,
        photo=FSInputFile(photo_path),
        caption=text,
        parse_mode='HTML',
        reply_markup=builder.as_markup()
    )
    await callback_query.answer()

# --- Token selection handler ---
@dp.callback_query(lambda c: c.data and c.data.startswith('token_'))
async def process_token(callback_query: types.CallbackQuery, state: FSMContext):
    if callback_query.data:
        token = callback_query.data.split('_')[1].capitalize()
        await state.update_data(token=token)
        msg = callback_query.message
        if not msg or not hasattr(msg, 'chat'):
            await callback_query.answer()
            return
        await safe_delete_message(msg)
        photo_path = os.path.join(os.path.dirname(__file__), 'photo.jpg')
        sent = await bot.send_photo(
            chat_id=msg.chat.id,
            photo=FSInputFile(photo_path),
            caption=(
                f'Вы выбрали токен: <b>{token}</b>\n\n'
                'Пожалуйста, укажите, сколько штук вы хотите приобрести:'
            ),
            parse_mode="HTML",
            reply_markup=None
        )
        # Сохраняю message_id последнего сообщения бота в state
        await state.update_data(last_bot_message_id=sent.message_id)
        await state.set_state(OrderStates.waiting_for_quantity)
    await callback_query.answer()

# --- Quantity input handler ---
@dp.message(OrderStates.waiting_for_quantity)
async def process_quantity(message: Message, state: FSMContext):
    await safe_delete_message(message)
    # Удаляю последнее сообщение бота (менюшку выбора количества)
    data = await state.get_data()
    last_bot_message_id = data.get('last_bot_message_id')
    if last_bot_message_id:
        try:
            await bot.delete_message(chat_id=message.chat.id, message_id=last_bot_message_id)
        except Exception:
            pass
    token = data.get('token')
    photo_path = os.path.join(os.path.dirname(__file__), 'photo.jpg')
    if not token:
        await bot.send_photo(
            chat_id=message.chat.id,
            photo=FSInputFile(photo_path),
            caption='Произошла ошибка. Попробуйте выбрать токен заново.',
            reply_markup=None
        )
        await state.clear()
        return
    if not message.text or not message.text.isdigit():
        await bot.send_photo(
            chat_id=message.chat.id,
            photo=FSInputFile(photo_path),
            caption='Пожалуйста, введите корректное положительное число.',
            reply_markup=None
        )
        return
    qty = int(message.text)
    if qty <= 0:
        await bot.send_photo(
            chat_id=message.chat.id,
            photo=FSInputFile(photo_path),
            caption='Пожалуйста, введите корректное положительное число.',
            reply_markup=None
        )
        return
    price_per_one = TOKEN_PRICES.get(token, 0)
    total = price_per_one * qty
    await state.update_data(quantity=qty, total=total)
    text = (
        f'<b>Токен:</b> {token}\n'
        f'<b>Количество:</b> {qty}\n'
        f'<b>Цена:</b> {total}$\n\n'
        'Выберите способ оплаты:'
    )
    sent = await bot.send_photo(
        chat_id=message.chat.id,
        photo=FSInputFile(photo_path),
        caption=text,
        parse_mode="HTML",
        reply_markup=get_payment_menu()
    )
    await state.update_data(last_bot_message_id=sent.message_id)
    await state.set_state(OrderStates.waiting_for_payment_method)

# --- Payment method handler ---
@dp.callback_query(lambda c: c.data and c.data.startswith('pay_'), OrderStates.waiting_for_payment_method)
async def process_payment_method(callback_query: types.CallbackQuery, state: FSMContext):
    await safe_delete_message(callback_query.message)
    data = await state.get_data()
    token = data.get('token')
    qty = data.get('quantity')
    total = data.get('total')
    photo_path = os.path.join(os.path.dirname(__file__), 'photo.jpg')
    if not (token and qty and total):
        if callback_query.message:
            await bot.send_photo(
                chat_id=callback_query.message.chat.id,
                photo=FSInputFile(photo_path),
                caption='Произошла ошибка. Попробуйте начать заказ заново.'
            )
        await state.clear()
        await callback_query.answer()
        return
    method = callback_query.data
    if method == 'pay_cryptobot':
        # Добавляем комиссию 3% к сумме для CryptoBot
        total_with_fee = total * 1.03
        
        # Создаём invoice через CryptoBot API (новый домен)
        payload = {
            'asset': 'USDT',
            'amount': f'{total_with_fee:.2f}',
            'description': f'{token} x{qty}',
            'hidden_message': 'Спасибо за оплату!',
            'paid_btn_name': 'viewItem',
            'paid_btn_url': 'https://t.me/ofgeks',
            'payload': f'{callback_query.from_user.id}:{token}:{qty}'
        }
        headers = {'Crypto-Pay-API-Token': CRYPTOBOT_API_TOKEN}
        
        logging.info(f"Creating CryptoBot invoice with payload: {payload}")
        logging.info(f"Using API URL: {CRYPTOBOT_API_URL}createInvoice")
        
        resp = requests.post(CRYPTOBOT_API_URL + 'createInvoice', json=payload, headers=headers)
        logging.info(f"CryptoBot createInvoice response status: {resp.status_code}")
        logging.info(f"CryptoBot createInvoice response: {resp.text}")
        
        invoice_url = None
        invoice_id = None
        if resp.ok:
            data_json = resp.json()
            logging.info(f"Parsed createInvoice response: {data_json}")
            
            if data_json.get('ok') and data_json.get('result'):
                invoice_url = data_json['result']['pay_url']
                invoice_id = data_json['result']['invoice_id']
                logging.info(f"Created invoice - URL: {invoice_url}, ID: {invoice_id}")
            else:
                logging.error(f"Unexpected createInvoice response structure: {data_json}")
        else:
            logging.error(f"Failed to create invoice: {resp.status_code} - {resp.text}")
            await bot.send_message(callback_query.message.chat.id, 'Ошибка при создании счета в CryptoBot. Попробуйте позже.')
            await state.clear()
            await callback_query.answer()
            return
        from aiogram.types import InlineKeyboardButton
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.button(text='💸 Оплатить', url=invoice_url)
        builder.button(text='✅ Я оплатил', callback_data='cryptobot_paid')
        builder.adjust(1, 1)
        text = (
            f'Для оплаты через CryptoBot нажмите кнопку ниже:\n\n'
            f'<b>Сумма к оплате:</b> ${total_with_fee:.2f} USDT\n'
            f'<i>(включая комиссию сервиса 3%)</i>\n\n'
            'После оплаты нажмите кнопку "Я оплатил".'
        )
        await bot.send_photo(
            chat_id=callback_query.message.chat.id,
            photo=FSInputFile(photo_path),
            caption=text,
            parse_mode='HTML',
            reply_markup=builder.as_markup()
        )
        await state.update_data(cryptobot_token=token, cryptobot_qty=qty, cryptobot_invoice_id=invoice_id)
    else:
        if method == 'pay_crypto':
            pay_method = 'Криптоперевод'
        elif method == 'pay_card':
            pay_method = 'СБП | Карта РФ/UA'
        else:
            pay_method = '—'
        text = (
            f'<b>Токен:</b> {token}\n'
            f'<b>Количество:</b> {qty}\n'
            f'<b>Способ оплаты:</b> {pay_method}\n'
            f'<b>Цена:</b> {total}$\n\n'
            'Перешлите это сообщение <a href="https://t.me/ofgeks">менеджеру</a>, чтобы продолжить покупку.'
        )
        if callback_query.message:
            await bot.send_photo(
                chat_id=callback_query.message.chat.id,
                photo=FSInputFile(photo_path),
                caption=text,
                parse_mode="HTML"
            )
        await state.clear()
    await callback_query.answer()

@dp.callback_query(lambda c: c.data == 'cryptobot_paid')
async def process_cryptobot_paid(callback_query: types.CallbackQuery, state: FSMContext):
    await safe_delete_message(callback_query.message)
    data = await state.get_data()
    token = data.get('cryptobot_token')
    qty = data.get('cryptobot_qty')
    invoice_id = data.get('cryptobot_invoice_id')
    photo_path = os.path.join(os.path.dirname(__file__), 'photo.jpg')
    chat = getattr(callback_query.message, 'chat', None)
    chat_id = chat.id if chat else callback_query.from_user.id
    
    logging.info(f"Checking payment for invoice_id: {invoice_id}, token: {token}, qty: {qty}")
    
    if not token or not qty or not invoice_id:
        await bot.send_message(chat_id, 'Платеж не найден или не оплачен. Пожалуйста, оплатите счет через CryptoBot.')
        await callback_query.answer()
        return
    
    # Check payment status via CryptoBot API
    headers = {'Crypto-Pay-API-Token': CRYPTOBOT_API_TOKEN}
    try:
        url = CRYPTOBOT_API_URL + f'getInvoices?invoice_ids={invoice_id}'
        logging.info(f"Requesting to: {url}")
        
        resp = requests.get(url, headers=headers, timeout=10)
        logging.info(f"Response status: {resp.status_code}")
        logging.info(f"Response content: {resp.text}")
        
        paid = False
        
        if resp.ok:
            data_json = resp.json()
            logging.info(f"Parsed JSON: {data_json}")
            
            # Check if response has the expected structure
            if data_json.get('ok') and data_json.get('result'):
                # CryptoBot API returns result.items array
                if 'items' in data_json['result']:
                    invoices = data_json['result']['items']
                else:
                    invoices = data_json['result']
                
                if len(invoices) > 0:
                    invoice = invoices[0]
                    invoice_status = invoice.get('status')
                    logging.info(f"Invoice status: {invoice_status}")
                    
                    if invoice_status == 'paid':
                        paid = True
                        logging.info("Payment confirmed as paid")
                    else:
                        logging.info(f"Payment status is: {invoice_status}")
                else:
                    logging.warning("No invoices found in response")
            else:
                logging.warning(f"Response structure unexpected: {data_json}")
        else:
            logging.error(f"HTTP error: {resp.status_code}")
        
        if paid:
            # Generate tokens in the specified quantity
            tokens = generate_tokens(int(qty))
            tokens_text = '\n'.join(tokens)
            
            text = (
                f'<b>Спасибо за покупку!</b> ✅\n\n'
                f'<b>Токен:</b> {token}\n'
                f'<b>Количество:</b> {qty}\n\n'
                f'<b>Ваши токены:</b>\n{tokens_text}'
            )
            
            await bot.send_photo(
                chat_id=chat_id,
                photo=FSInputFile(photo_path),
                caption=text,
                parse_mode="HTML"
            )
            logging.info(f"Tokens generated and sent successfully for {qty} tokens")
        else:
            await bot.send_message(chat_id, 'Платеж не найден или не оплачен. Пожалуйста, оплатите счет через CryptoBot.')
            logging.warning("Payment not confirmed as paid")
            
    except Exception as e:
        logging.error(f"Error checking CryptoBot payment: {e}", exc_info=True)
        await bot.send_message(chat_id, 'Ошибка при проверке платежа. Попробуйте позже.')
    
    await state.clear()
    await callback_query.answer()

@dp.callback_query(lambda c: c.data == 'back_main')
async def process_back_main(callback_query: types.CallbackQuery):
    msg = callback_query.message
    if msg and hasattr(msg, 'bot') and msg.bot:
        await msg.bot.edit_message_caption(
            chat_id=msg.chat.id,
            message_id=msg.message_id,
            caption='Добро пожаловать в <b>Issuance</b>! ✨\n\nЗдесь вы можете ознакомиться с нашим каталогом токенов или связаться с поддержкой.\n<i>Пожалуйста, выберите действие с помощью кнопок ниже. 🎲</i>',
            reply_markup=get_main_menu(),
            parse_mode='HTML'
        )
    elif msg:
        await msg.answer('Добро пожаловать в <b>Issuance</b>! ✨\n\nЗдесь вы можете ознакомиться с нашим каталогом токенов или связаться с поддержкой.\n<i>Пожалуйста, выберите действие с помощью кнопок ниже. 🎲</i>', reply_markup=get_main_menu(), parse_mode='HTML')
    await callback_query.answer()

@dp.message(OrderStates.waiting_for_payment_method)
async def process_main_menu_from_payment(message: Message, state: FSMContext):
    if message.text == 'Главное меню':
        photo_path = os.path.join(os.path.dirname(__file__), 'photo.jpg')
        await state.clear()
        await message.answer_photo(
            FSInputFile(photo_path),
            caption=(
                'Добро пожаловать в <b>Issuance</b>! ✨\n\n'
                'Здесь вы можете ознакомиться с нашим каталогом токенов или связаться с поддержкой.\n'
                '<i>Пожалуйста, выберите действие с помощью кнопок ниже. 🎲</i>'
            ),
            reply_markup=None,
            parse_mode='HTML'
        )

async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main()) 