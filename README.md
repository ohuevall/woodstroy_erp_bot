# ERP-lite Telegram Bot (Строительная компания)

MVP Telegram-бот для учета финансов стройки:
- объекты строительства,
- продажи доски на базе,
- доходы/расходы по объектам,
- общие расходы компании,
- отчеты по объектам,
- общий баланс компании.

Хранилище данных: **Google Sheets** (без PostgreSQL и других БД).

## Стек
- Python 3.12
- aiogram 3
- Google Sheets API (`gspread` + `google-auth`)
- dotenv
- asyncio

## Структура проекта

```text
project/
├── bot.py
├── config.py
├── handlers/
├── states/
├── services/
├── keyboards/
├── sheets/
├── utils/
├── requirements.txt
├── .env.example
└── README.md
```

## 1. Создание Telegram-бота
1. Откройте [@BotFather](https://t.me/BotFather).
2. Выполните `/newbot`.
3. Получите токен и сохраните его в `.env` как `BOT_TOKEN`.

## 2. Подключение Google Sheets API

### 2.1 Создайте Google Sheet
1. Создайте новую таблицу Google Sheets.
2. Скопируйте ID из URL:
   `https://docs.google.com/spreadsheets/d/<GOOGLE_SHEET_ID>/edit`
3. Вставьте в `.env` как `GOOGLE_SHEET_ID`.

### 2.2 Создайте Service Account
1. Перейдите в [Google Cloud Console](https://console.cloud.google.com/).
2. Создайте проект (или используйте существующий).
3. Включите APIs:
   - Google Sheets API
   - Google Drive API
4. Создайте Service Account: `IAM & Admin -> Service Accounts`.
5. Создайте ключ JSON (`Keys -> Add key -> Create new key -> JSON`).
6. Сохраните JSON в проект, например: `./credentials/service-account.json`.
7. Укажите путь в `.env`:
   `GOOGLE_SERVICE_ACCOUNT_FILE=credentials/service-account.json`

### 2.3 Выдайте доступ таблице
1. Откройте JSON ключ и найдите `client_email`.
2. В Google Sheets нажмите `Share`.
3. Добавьте `client_email` как Editor.

## 3. Установка и локальный запуск

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# заполните .env
python bot.py
```

Для текущего проекта `.env` должен содержать:

```env
BOT_TOKEN=your_telegram_bot_token
GOOGLE_SHEET_ID=1eKOH9_NMFDxnb2bMKEKMxiQofykaW5I8-7eE44iJ53Q
GOOGLE_SERVICE_ACCOUNT_FILE=service-account.json
TELEGRAM_PROXY_URL=
```

Если VPS не открывает `https://api.telegram.org`, добавьте прокси:

```env
TELEGRAM_PROXY_URL=http://user:password@host:port
```

Для SOCKS-прокси:

```env
TELEGRAM_PROXY_URL=socks5://user:password@host:port
```

Проверить только подключение Google Sheets можно так:

```bash
python test_google_connection.py
```

Ожидаемый результат:

```text
Google Sheets connected
Spreadsheet: Woodstroy Finance
```

При первом запуске бот автоматически создаст листы:
- `objects`
- `company_expenses`
- `dashboard`
- `base_sales`

При создании объекта бот создаст вкладку формата:
- `OBJ_<id>_<name>`

## 4. Что умеет MVP
- Главное меню с inline keyboard.
- Создание объекта через FSM wizard.
- Добавление расхода/дохода по объекту.
- Добавление общего расхода компании.
- Отчет по объекту:
  - доход
  - расход
  - прибыль
- Общий баланс компании:
  - суммарный доход объектов
  - выручка базы
  - расходы объектов
  - общие расходы компании
  - чистая прибыль
- Автообновление `dashboard` после операций.

## 5. Деплой на VPS (systemd)

### 5.1 Подготовка сервера
```bash
sudo apt update
sudo apt install -y python3.12 python3.12-venv git
```

### 5.2 Развертывание
```bash
git clone <your_repo_url> erp_bot
cd erp_bot
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# заполните .env
```

### 5.3 Создайте systemd unit
`/etc/systemd/system/erp-bot.service`

```ini
[Unit]
Description=ERP Lite Telegram Bot
After=network.target

[Service]
User=YOUR_USER
WorkingDirectory=/home/YOUR_USER/erp_bot
Environment="PYTHONUNBUFFERED=1"
ExecStart=/home/YOUR_USER/erp_bot/.venv/bin/python /home/YOUR_USER/erp_bot/bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### 5.4 Запуск
```bash
sudo systemctl daemon-reload
sudo systemctl enable erp-bot
sudo systemctl start erp-bot
sudo systemctl status erp-bot
```

## 6. Важные заметки
- Если бот не видит таблицу: проверьте доступ `Share` для `client_email` service account.
- Если ошибка авторизации: проверьте путь `GOOGLE_SERVICE_ACCOUNT_FILE`.
- Если формат денег вводится с запятой, бот тоже корректно парсит сумму (`125000,50`).
