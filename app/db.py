"""اتصال به SQLite و ساخت جدول‌ها."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

import aiosqlite

from app.config import db_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    full_name TEXT DEFAULT '',
    username TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    price INTEGER NOT NULL,
    photo_url TEXT DEFAULT '',
    stock INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cart (
    user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    qty INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (user_id, product_id)
);

CREATE TABLE IF NOT EXISTS coupons (
    code TEXT PRIMARY KEY,
    percent INTEGER NOT NULL,
    max_uses INTEGER NOT NULL DEFAULT 0,
    used INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    code TEXT NOT NULL,
    subtotal INTEGER NOT NULL,
    discount INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL,
    address TEXT NOT NULL DEFAULT '',
    phone TEXT DEFAULT '',
    coupon TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    authority TEXT DEFAULT '',
    ref_id TEXT DEFAULT '',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER,
    title TEXT NOT NULL,
    price INTEGER NOT NULL,
    qty INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_items_order ON order_items(order_id);
"""

SEED_PRODUCTS = [
    ("قهوه اسپرسو ۲۵۰ گرمی", "ترکیب ۷۰٪ عربیکا و ۳۰٪ روبوستا، تازه‌رست", 185_000, 25),
    ("دمنوش به‌لیمو", "بسته ۲۰ عددی، طبیعی و بدون شکر", 95_000, 40),
    ("ماگ سرامیکی", "۳۵۰ میلی‌لیتر، طرح مینیمال", 240_000, 12),
    ("قوری شیشه‌ای", "۶۰۰ میلی‌لیتر، مقاوم به حرارت", 390_000, 8),
]


@asynccontextmanager
async def connect() -> AsyncIterator[aiosqlite.Connection]:
    db = await aiosqlite.connect(db_path())
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON")
    try:
        yield db
    finally:
        await db.close()


async def init_db(seed: bool = True) -> None:
    async with connect() as db:
        await db.executescript(SCHEMA)
        if seed:
            cursor = await db.execute("SELECT COUNT(*) AS n FROM products")
            row = await cursor.fetchone()
            if row["n"] == 0:
                await db.executemany(
                    "INSERT INTO products (title, description, price, stock) VALUES (?, ?, ?, ?)",
                    SEED_PRODUCTS,
                )
            await db.execute(
                "INSERT OR IGNORE INTO coupons (code, percent, max_uses) VALUES ('WELCOME10', 10, 100)"
            )
        await db.commit()
