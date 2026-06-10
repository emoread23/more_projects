# 🚀 НАЧНИТЕ ЗДЕСЬ

## Telegram Bot для скупки Telegram-сессий

### ✅ Что уже готово

Полностью функциональный бот с:
- 🔐 Система регистрации/входа
- 📤 Загрузка файлов сессий (.session, .rar, .zip)
- 👤 Профиль пользователя с балансом и статистикой
- 💸 Система выводов (TON, TRC, ETH, BEP20)
- 📜 История выводов
- 🎁 Реферальная система (разблокируется после 250 валидных сессий)
- 🔐 Смена пароля
- 🛠 Admin CLI tools для управления

### 📋 Быстрый чеклист запуска

```
[ ] 1. Получить токен от @BotFather в Telegram
[ ] 2. Установить Python 3.9+ (если не установлен)
[ ] 3. Создать файл .env из .env.example
[ ] 4. Заполнить BOT_TOKEN в .env
[ ] 5. Узнать свой Telegram ID (@userinfobot)
[ ] 6. Добавить свой ID в ADMIN_IDS в .env
[ ] 7. Запустить: pip install -r requirements.txt
[ ] 8. Добавить approved username через admin_tools.py
[ ] 9. Запустить бота: python bot.py
[ ] 10. Протестировать регистрацию в боте
```

### 🎯 Первый запуск за 5 минут

#### Шаг 1: Получите токен бота
1. Откройте [@BotFather](https://t.me/BotFather) в Telegram
2. Отправьте `/newbot`
3. Следуйте инструкциям
4. Скопируйте токен (выглядит как: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`)

#### Шаг 2: Настройте .env файл

**Windows:**
```cmd
copy .env.example .env
notepad .env
```

**Linux/Mac:**
```bash
cp .env.example .env
nano .env
```

Заполните:
```env
BOT_TOKEN=ваш_токен_сюда
ADMIN_IDS=ваш_telegram_id
LOGS_CHAT_ID=
```

> 💡 Узнайте свой Telegram ID через [@userinfobot](https://t.me/userinfobot)

#### Шаг 3: Установите зависимости

**Windows:**
```cmd
pip install -r requirements.txt
```

**Linux/Mac:**
```bash
pip3 install -r requirements.txt
```

#### Шаг 4: Добавьте первый approved username

**Windows:**
```cmd
python admin_tools.py
```

**Linux/Mac:**
```bash
python3 admin_tools.py
```

В меню:
- Выберите `1` (Add approved username)
- Введите username, например: `admin`
- Этот username теперь можно использовать при регистрации

#### Шаг 5: Запустите бота

**Windows:**
```cmd
python bot.py
# или просто
start.bat
```

**Linux/Mac:**
```bash
python3 bot.py
# или
chmod +x start.sh && ./start.sh
```

#### Шаг 6: Протестируйте

1. Откройте вашего бота в Telegram
2. Нажмите `/start`
3. Выберите "Register"
4. Зарегистрируйтесь, используя approved username
5. ✅ Готово!

### 📚 Документация

| Файл | Описание |
|------|----------|
| **QUICKSTART.md** | Подробная инструкция по первому запуску |
| **README.md** | Полная документация проекта |
| **USAGE.md** | Руководство для пользователей и администраторов |
| **STRUCTURE.md** | Детальная структура проекта |

### 🎮 Основные команды

#### Для пользователей (в боте):
- `/start` - Начать работу / Войти

#### Для администраторов (в консоли):

**Управление:**
```bash
python admin_tools.py
```

**Запуск бота:**
```bash
python bot.py
# или
start.bat (Windows)
./start.sh (Linux/Mac)
```

### 🔧 Настройка параметров

Все настройки в файле `config.py`:

```python
# Минимальная сумма вывода
MIN_WITHDRAWAL_AMOUNT = 10.0

# Цена за сессию
SESSION_PRICE_MIN = 1.0
SESSION_PRICE_MAX = 5.0

# Лимиты
MAX_FILE_SIZE_MB = 100

# Статусы
MIN_VALID_SESSIONS_FOR_VERIFIED = 25
MIN_VALID_SESSIONS_FOR_REFERRAL = 250
```

### 📊 Структура файлов

```
skupkol/
├── bot.py                  # 🤖 Главный файл бота
├── config.py              # ⚙️ Настройки
├── database.py            # 💾 База данных
├── keyboards.py           # ⌨️ Клавиатуры
├── texts.py               # 📝 Тексты сообщений
├── utils.py               # 🛠 Утилиты
├── admin_tools.py         # 👨‍💼 CLI для админов
├── handlers/              # 📁 Обработчики
│   ├── auth.py           # 🔐 Регистрация/вход
│   ├── menu.py           # 🏠 Главное меню
│   ├── sessions.py       # 📤 Загрузка сессий
│   ├── profile.py        # 👤 Профиль
│   ├── withdrawal.py     # 💸 Вывод средств
│   └── withdrawal_history.py
├── README.md              # 📖 Документация
├── QUICKSTART.md          # 🚀 Быстрый старт
├── USAGE.md               # 📘 Руководство
├── STRUCTURE.md           # 🏗 Структура
├── requirements.txt       # 📦 Зависимости
└── .env                   # 🔐 Конфигурация (создать!)
```

### 🎯 Функционал для клиентов

✅ **Готово:**
- Регистрация с invitation-only системой
- Загрузка файлов сессий
- Просмотр баланса и статистики
- Вывод средств на 4 криптосети
- История выводов
- Смена пароля
- Система статусов (Unverified → Verified)
- Реферальная система (разблокируется)

### 🎯 Функционал для админов

✅ **Готово:**
- CLI инструменты управления
- Добавление/удаление approved usernames
- Просмотр пользователей
- Тестирование (добавление баланса, симуляция проверки)

⏳ **В разработке:**
- Admin panel в Telegram
- Автоматическая проверка сессий
- Обработка выводов через бот
- Система тикетов поддержки
- Broadcast сообщения

### 🧪 Тестирование

#### 1. Тест регистрации
```
/start → Register → введите данные → успешно
```

#### 2. Тест загрузки
```
Submit Sessions → загрузите .rar файл → Submit for Review → успешно
```

#### 3. Тест баланса (через admin_tools)
```bash
python admin_tools.py
5 → username → 50 → баланс добавлен
```

#### 4. Тест вывода
```
Profile → Withdraw → 100% → Crypto → TON → введите адрес → подтвердите
```

### ❗ Важные заметки

#### Безопасность
- ⚠️ **НЕ ПУБЛИКУЙТЕ** файл `.env`
- ⚠️ **НЕ ДЕЛИТЕСЬ** токеном бота
- ✅ Регулярно делайте бэкап `database.db`
- ✅ Используйте сильные пароли

#### База данных
- Файл: `database.db` (создаётся автоматически)
- Бэкап: `copy database.db database_backup.db`
- Просмотр: используйте DB Browser for SQLite

#### Логи
- Консоль: все события
- Telegram: важные события (если настроен LOGS_CHAT_ID)

### 🆘 Частые проблемы

**Бот не запускается:**
```bash
# Проверьте Python
python --version  # должен быть 3.9+

# Переустановите зависимости
pip install -r requirements.txt --force-reinstall

# Проверьте .env файл
notepad .env  # Windows
cat .env      # Linux/Mac
```

**Не могу зарегистрироваться:**
```bash
# Добавьте approved username
python admin_tools.py → 1 → введите username
```

**Ошибка при загрузке файла:**
- Проверьте формат (.session, .rar, .zip)
- Проверьте размер (макс 100 MB)
- Проверьте права доступа к папке uploads/

### 📞 Следующие шаги

После успешного запуска:

1. ✅ Протестируйте все функции
2. 📖 Прочитайте USAGE.md для деталей
3. ⚙️ Настройте параметры в config.py
4. 🎨 Кастомизируйте тексты в texts.py (если нужно)
5. 🚀 Пригласите первых пользователей

### 💡 Полезные ссылки

- [Python Downloads](https://www.python.org/downloads/)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [DB Browser for SQLite](https://sqlitebrowser.org/)

### 📈 Мониторинг

**Проверка работы:**
```bash
# Запущен ли бот?
ps aux | grep bot.py  # Linux/Mac

# Размер базы
ls -lh database.db  # Linux/Mac
dir database.db     # Windows

# Логи
tail -f bot.log  # если настроены
```

---

## 🎉 Готово к работе!

Бот полностью функционален и готов к использованию.

**Вопросы?** → Читайте документацию в папке проекта

**Начать работу?** → Следуйте чеклисту выше

**Удачи! 🚀**

