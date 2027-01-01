# TABACCO KRASNODAR — Telegram-магазин

Бот-магазин для Краснодара: каталог брендов с цветами и ценами, районы доставки, корзина, заказы, админ-статистика и оплата криптовалютой через [@xRocket](https://t.me/xRocket).

## Что умеет
- Выбор района доставки
- Каталог: бренд → цвета и цена пачки → корзина
- Оформление заказа (адрес и телефон)
- Счёт в @xRocket (USDT), кнопка «Оплатить», автопроверка оплаты
- Чек администратору при создании заказа и при успешной оплате
- Админ-панель: статистика, заказы, смена статуса, объявления

## Требования
- Python 3.10+
- Токен бота от [@BotFather](https://t.me/BotFather)
- API-токен приложения в [@xRocket](https://t.me/xRocket)

## Установка (Windows PowerShell)
```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Заполните `.env`:
- `BOT_TOKEN` — токен бота
- `ADMIN_ID` — ваш числовой Telegram ID (сюда приходят чеки)
- `XROCKET_API_TOKEN` — токен приложения xRocket Pay

Как получить токен xRocket:
1. Откройте @xRocket → **Pay API** → **Create an app**
2. В приложении: **Settings → API Version → Current**
3. **Settings → API Token** — скопируйте в `XROCKET_API_TOKEN`
4. Если приложение ещё на Legacy API, поставьте `XROCKET_API_MODE=legacy`

## Запуск
```powershell
python bot.py
```

## Команды администратора
- `/admin` — панель
- `/stats` — статистика
- `/orders` — последние заказы
- `/setnotice текст` — объявление для покупателей

Продажа только после подтверждения возраста 18+.
