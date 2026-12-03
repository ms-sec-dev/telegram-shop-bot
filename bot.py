"""ربات فروشگاهی نمونه تلگرام — aiogram 3 + SQLite

امکانات: نمایش محصولات، سبد خرید، ثبت سفارش با آدرس، اطلاع‌رسانی به ادمین
"""

import asyncio
import logging
import os

import aiosqlite
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID") or 0)
DB_PATH = os.getenv("DB_PATH", "shop.db")

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
log = logging.getLogger("shop-bot")

router = Router()

SEED_PRODUCTS = [
    ("قهوه اسپرسو ۲۵۰ گرمی", 185_000, "ترکیب ۷۰٪ عربیکا و ۳۰٪ روبوستا"),
    ("دمنوش به‌لیمو", 95_000, "بسته ۲۰ عددی، طبیعی و بدون شکر"),
    ("ماگ سرامیکی", 240_000, "۳۵۰ میلی‌لیتر، طرح مینیمال"),
]


class OrderFlow(StatesGroup):
    address = State()


def money(value: int) -> str:
    return f"{value:,} تومان"


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                price INTEGER NOT NULL,
                description TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS cart (
                user_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                qty INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (user_id, product_id)
            );
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                total INTEGER NOT NULL,
                address TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        cursor = await db.execute("SELECT COUNT(*) FROM products")
        if (await cursor.fetchone())[0] == 0:
            await db.executemany(
                "INSERT INTO products (title, price, description) VALUES (?, ?, ?)",
                SEED_PRODUCTS,
            )
        await db.commit()


async def get_products() -> list[tuple[int, str, int, str]]:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, title, price, description FROM products ORDER BY id"
        )
        return list(await cursor.fetchall())


async def add_to_cart(user_id: int, product_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO cart (user_id, product_id, qty) VALUES (?, ?, 1)
            ON CONFLICT(user_id, product_id) DO UPDATE SET qty = qty + 1
            """,
            (user_id, product_id),
        )
        await db.commit()


async def get_cart(user_id: int) -> list[tuple[str, int, int]]:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            SELECT p.title, p.price, c.qty
            FROM cart c JOIN products p ON p.id = c.product_id
            WHERE c.user_id = ?
            """,
            (user_id,),
        )
        return list(await cursor.fetchall())


async def clear_cart(user_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM cart WHERE user_id = ?", (user_id,))
        await db.commit()


async def create_order(user_id: int, total: int, address: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO orders (user_id, total, address) VALUES (?, ?, ?)",
            (user_id, total, address),
        )
        await db.commit()
        return cursor.lastrowid


async def get_user_orders(user_id: int) -> list[tuple[int, int, str]]:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, total, created_at FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 5",
            (user_id,),
        )
        return list(await cursor.fetchall())


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🛍 محصولات", callback_data="catalog")],
            [InlineKeyboardButton(text="🛒 سبد خرید", callback_data="cart")],
            [InlineKeyboardButton(text="📦 سفارش‌های من", callback_data="orders")],
            [InlineKeyboardButton(text="ℹ️ درباره ما", callback_data="about")],
        ]
    )


@router.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(
        f"سلام {message.from_user.first_name} 👋\n"
        "به فروشگاه نمونه خوش آمدید.\n"
        "از منوی زیر انتخاب کنید:",
        reply_markup=main_menu(),
    )


@router.message(Command("help"))
async def help_command(message: Message) -> None:
    await message.answer(
        "دستورها:\n"
        "/start — منوی اصلی\n"
        "/help — راهنما\n\n"
        "برای خرید، محصول را از منو انتخاب و به سبد اضافه کنید.",
    )


@router.callback_query(F.data == "catalog")
async def catalog(callback: CallbackQuery) -> None:
    products = await get_products()
    rows = [
        [InlineKeyboardButton(text=f"{title} — {money(price)}", callback_data=f"add:{pid}")]
        for pid, title, price, _ in products
    ]
    rows.append([InlineKeyboardButton(text="⬅️ بازگشت", callback_data="menu")])
    await callback.message.edit_text(
        "🛍 <b>محصولات موجود</b>\nبرای افزودن به سبد روی هر محصول بزنید:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("add:"))
async def add_product(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split(":")[1])
    await add_to_cart(callback.from_user.id, product_id)
    await callback.answer("به سبد خرید اضافه شد ✅")


@router.callback_query(F.data == "cart")
async def show_cart(callback: CallbackQuery) -> None:
    items = await get_cart(callback.from_user.id)
    if not items:
        await callback.message.edit_text(
            "🛒 سبد خرید شما خالی است.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="🛍 مشاهده محصولات", callback_data="catalog")],
                    [InlineKeyboardButton(text="⬅️ بازگشت", callback_data="menu")],
                ]
            ),
        )
        await callback.answer()
        return

    total = sum(price * qty for _, price, qty in items)
    lines = [f"• {title} × {qty} = {money(price * qty)}" for title, price, qty in items]
    await callback.message.edit_text(
        "🛒 <b>سبد خرید</b>\n\n" + "\n".join(lines) + f"\n\n<b>جمع کل:</b> {money(total)}",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="✅ ثبت سفارش", callback_data="checkout")],
                [InlineKeyboardButton(text="⬅️ بازگشت", callback_data="menu")],
            ]
        ),
    )
    await callback.answer()


@router.callback_query(F.data == "checkout")
async def checkout(callback: CallbackQuery, state: FSMContext) -> None:
    items = await get_cart(callback.from_user.id)
    if not items:
        await callback.answer("سبد خرید خالی است.", show_alert=True)
        return
    total = sum(price * qty for _, price, qty in items)
    await state.update_data(total=total)
    await state.set_state(OrderFlow.address)
    await callback.message.edit_text(
        f"📍 مبلغ قابل پرداخت: <b>{money(total)}</b>\n"
        "لطفاً آدرس و شماره تماس خود را ارسال کنید:"
    )
    await callback.answer()


@router.message(OrderFlow.address, F.text)
async def save_address(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    total = data.get("total", 0)
    order_id = await create_order(message.from_user.id, total, message.text)
    await clear_cart(message.from_user.id)
    await state.clear()

    await message.answer(
        f"✅ سفارش شما با شماره <b>#{order_id}</b> ثبت شد.\n"
        "همکاران ما به‌زودی برای هماهنگی پرداخت با شما تماس می‌گیرند.",
        reply_markup=main_menu(),
    )

    if ADMIN_ID:
        await bot.send_message(
            ADMIN_ID,
            f"🔔 <b>سفارش جدید #{order_id}</b>\n"
            f"کاربر: {message.from_user.full_name} (@{message.from_user.username or '—'})\n"
            f"مبلغ: {money(total)}\n"
            f"آدرس: {message.text}",
        )


@router.callback_query(F.data == "orders")
async def my_orders(callback: CallbackQuery) -> None:
    orders = await get_user_orders(callback.from_user.id)
    if not orders:
        text = "📦 هنوز سفارشی ثبت نکرده‌اید."
    else:
        text = "📦 <b>آخرین سفارش‌های شما</b>\n\n" + "\n".join(
            f"#{oid} — {money(total)} — {created}" for oid, total, created in orders
        )
    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ بازگشت", callback_data="menu")]]
        ),
    )
    await callback.answer()


@router.callback_query(F.data == "about")
async def about(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "ℹ️ <b>درباره فروشگاه نمونه</b>\n\n"
        "این ربات یک نمونه‌کار آموزشی است که با aiogram 3 و SQLite ساخته شده.\n"
        "پرداخت آنلاین، پنل مدیریت و پشتیبانی چندزبانه قابل اضافه شدن است.",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ بازگشت", callback_data="menu")]]
        ),
    )
    await callback.answer()


@router.callback_query(F.data == "menu")
async def back_to_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text("منوی اصلی:", reply_markup=main_menu())
    await callback.answer()


@router.message(Command("id"))
async def show_id(message: Message) -> None:
    await message.answer(f"آیدی عددی شما: <code>{message.from_user.id}</code>")


async def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN تنظیم نشده است. فایل .env را از .env.example بسازید.")
    await init_db()
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    log.info("ربات فروشگاه در حال اجراست...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit) as exc:
        log.info("خروج: %s", exc)
