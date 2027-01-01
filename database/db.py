import json
from typing import Any

import aiosqlite

from config import DB_PATH


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                district TEXT,
                phone TEXT,
                address TEXT,
                age_ok INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS cart (
                user_id INTEGER NOT NULL,
                product_id TEXT NOT NULL,
                qty INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (user_id, product_id)
            );
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                first_name TEXT,
                district TEXT,
                address TEXT,
                phone TEXT,
                items_json TEXT NOT NULL,
                amount_rub INTEGER NOT NULL,
                amount_crypto TEXT NOT NULL,
                currency TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending_payment',
                invoice_id TEXT,
                client_invoice_id TEXT,
                pay_link TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                paid_at TEXT,
                delivered_at TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id);
            CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
            """
        )
        await db.commit()


async def save_user(user_id: int, username: str | None, first_name: str | None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO users(user_id, username, first_name) VALUES(?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET username=excluded.username, first_name=excluded.first_name",
            (user_id, username, first_name),
        )
        await db.commit()


async def get_user(user_id: int) -> dict[str, Any] | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def set_age_ok(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET age_ok=1 WHERE user_id=?", (user_id,))
        await db.commit()


async def set_district(user_id: int, district: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET district=? WHERE user_id=?", (district, user_id))
        await db.commit()


async def set_contact(user_id: int, phone: str | None = None, address: str | None = None):
    async with aiosqlite.connect(DB_PATH) as db:
        if phone is not None:
            await db.execute("UPDATE users SET phone=? WHERE user_id=?", (phone, user_id))
        if address is not None:
            await db.execute("UPDATE users SET address=? WHERE user_id=?", (address, user_id))
        await db.commit()


async def get_notice() -> str:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT value FROM settings WHERE key='notice'")
        row = await cur.fetchone()
        return row[0] if row else "Пока нет объявлений."


async def set_notice(value: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO settings(key,value) VALUES('notice',?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (value,),
        )
        await db.commit()


async def cart_add(user_id: int, product_id: str, qty: int = 1):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO cart(user_id, product_id, qty) VALUES(?,?,?) "
            "ON CONFLICT(user_id, product_id) DO UPDATE SET qty=qty+excluded.qty",
            (user_id, product_id, qty),
        )
        await db.commit()


async def cart_set_qty(user_id: int, product_id: str, qty: int):
    async with aiosqlite.connect(DB_PATH) as db:
        if qty <= 0:
            await db.execute(
                "DELETE FROM cart WHERE user_id=? AND product_id=?",
                (user_id, product_id),
            )
        else:
            await db.execute(
                "UPDATE cart SET qty=? WHERE user_id=? AND product_id=?",
                (qty, user_id, product_id),
            )
        await db.commit()


async def cart_clear(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM cart WHERE user_id=?", (user_id,))
        await db.commit()


async def get_cart(user_id: int) -> list[tuple[str, int]]:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT product_id, qty FROM cart WHERE user_id=? ORDER BY product_id",
            (user_id,),
        )
        return [(r[0], r[1]) for r in await cur.fetchall()]


async def create_order(
    user_id: int,
    username: str | None,
    first_name: str | None,
    district: str,
    address: str,
    phone: str,
    items: list[dict],
    amount_rub: int,
    amount_crypto: str,
    currency: str,
) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            INSERT INTO orders(
                user_id, username, first_name, district, address, phone,
                items_json, amount_rub, amount_crypto, currency, status
            ) VALUES(?,?,?,?,?,?,?,?,?,?, 'pending_payment')
            """,
            (
                user_id,
                username,
                first_name,
                district,
                address,
                phone,
                json.dumps(items, ensure_ascii=False),
                amount_rub,
                amount_crypto,
                currency,
            ),
        )
        await db.commit()
        return cur.lastrowid


async def update_order_invoice(order_id: int, invoice_id: str, client_invoice_id: str, pay_link: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE orders SET invoice_id=?, client_invoice_id=?, pay_link=? WHERE id=?",
            (invoice_id, client_invoice_id, pay_link, order_id),
        )
        await db.commit()


async def set_order_status(order_id: int, status: str):
    extra = ""
    if status == "paid":
        extra = ", paid_at=CURRENT_TIMESTAMP"
    elif status == "delivered":
        extra = ", delivered_at=CURRENT_TIMESTAMP"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(f"UPDATE orders SET status=?{extra} WHERE id=?", (status, order_id))
        await db.commit()


async def get_order(order_id: int) -> dict[str, Any] | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM orders WHERE id=?", (order_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def get_user_orders(user_id: int, limit: int = 10) -> list[dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        )
        return [dict(r) for r in await cur.fetchall()]


async def list_orders(status: str | None = None, limit: int = 15) -> list[dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if status:
            cur = await db.execute(
                "SELECT * FROM orders WHERE status=? ORDER BY id DESC LIMIT ?",
                (status, limit),
            )
        else:
            cur = await db.execute("SELECT * FROM orders ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(r) for r in await cur.fetchall()]


async def pending_payment_orders() -> list[dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM orders WHERE status='pending_payment' AND invoice_id IS NOT NULL"
        )
        return [dict(r) for r in await cur.fetchall()]


async def get_stats() -> dict[str, Any]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        users = (await (await db.execute("SELECT COUNT(*) c FROM users")).fetchone())["c"]
        orders = (await (await db.execute("SELECT COUNT(*) c FROM orders")).fetchone())["c"]
        paid = (await (await db.execute("SELECT COUNT(*) c FROM orders WHERE status IN ('paid','delivered')")).fetchone())["c"]
        revenue = (await (await db.execute(
            "SELECT COALESCE(SUM(amount_rub),0) s FROM orders WHERE status IN ('paid','delivered')"
        )).fetchone())["s"]
        pending = (await (await db.execute("SELECT COUNT(*) c FROM orders WHERE status='pending_payment'")).fetchone())["c"]
        delivered = (await (await db.execute("SELECT COUNT(*) c FROM orders WHERE status='delivered'")).fetchone())["c"]
        cur = await db.execute(
            "SELECT district, COUNT(*) c FROM users WHERE district IS NOT NULL GROUP BY district ORDER BY c DESC"
        )
        districts = [(r["district"], r["c"]) for r in await cur.fetchall()]
        cur = await db.execute(
            """
            SELECT status, COUNT(*) c, COALESCE(SUM(amount_rub),0) s
            FROM orders GROUP BY status
            """
        )
        by_status = [(r["status"], r["c"], r["s"]) for r in await cur.fetchall()]
        return {
            "users": users,
            "orders": orders,
            "paid": paid,
            "revenue": revenue,
            "pending": pending,
            "delivered": delivered,
            "districts": districts,
            "by_status": by_status,
        }
