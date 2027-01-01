import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or 0)
DB_PATH = os.getenv("DB_PATH", "bot.sqlite3")
XROCKET_API_TOKEN = os.getenv("XROCKET_API_TOKEN", "").strip()
XROCKET_API_MODE = os.getenv("XROCKET_API_MODE", "pay").strip().lower()
PAY_CURRENCY = os.getenv("PAY_CURRENCY", "USDT").strip().upper()
USDT_RUB = float(os.getenv("USDT_RUB", "90") or 90)
INVOICE_TTL_SEC = int(os.getenv("INVOICE_TTL_SEC", "3600") or 3600)
DELIVERY_FEE_RUB = int(os.getenv("DELIVERY_FEE_RUB", "0") or 0)
SHOP_NAME = "TABACCO KRASNODAR"
CITY = "Краснодар"
