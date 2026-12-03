"""کیبوردهای شیشه‌ای ربات."""

from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.utils import money


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🛍 محصولات", callback_data="menu:catalog")],
            [InlineKeyboardButton(text="🛒 سبد خرید", callback_data="menu:cart")],
            [InlineKeyboardButton(text="📦 سفارش‌های من", callback_data="menu:orders")],
            [InlineKeyboardButton(text="ℹ️ درباره ما", callback_data="menu:about")],
        ]
    )


def catalog(products: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"{product['title']} — {money(product['price'])}",
                callback_data=f"prod:{product['id']}",
            )
        ]
        for product in products
    ]
    rows.append([InlineKeyboardButton(text="⬅️ بازگشت", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product_card(product: dict[str, Any]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="➕ افزودن به سبد", callback_data=f"add:{product['id']}"
                )
            ],
            [InlineKeyboardButton(text="🛒 سبد خرید", callback_data="menu:cart")],
            [InlineKeyboardButton(text="⬅️ محصولات", callback_data="menu:catalog")],
        ]
    )


def cart(items: list[dict[str, Any]], has_discount: bool) -> InlineKeyboardMarkup:
    rows = []
    for item in items:
        pid = item["product_id"]
        rows.append(
            [
                InlineKeyboardButton(text="➖", callback_data=f"cart:dec:{pid}"),
                InlineKeyboardButton(
                    text=f"{item['qty']} × {item['title'][:18]}", callback_data="noop"
                ),
                InlineKeyboardButton(text="➕", callback_data=f"cart:inc:{pid}"),
                InlineKeyboardButton(text="🗑", callback_data=f"cart:del:{pid}"),
            ]
        )
    if items:
        rows.append(
            [InlineKeyboardButton(text="✅ ثبت سفارش", callback_data="cart:checkout")]
        )
        if not has_discount:
            rows.append(
                [InlineKeyboardButton(text="🎟 کد تخفیف", callback_data="cart:coupon")]
            )
        rows.append(
            [InlineKeyboardButton(text="🧹 خالی کردن سبد", callback_data="cart:clear")]
        )
    rows.append([InlineKeyboardButton(text="⬅️ بازگشت", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def pay(url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 پرداخت آنلاین", url=url)],
            [InlineKeyboardButton(text="📦 سفارش‌های من", callback_data="menu:orders")],
        ]
    )


def back_to_main() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⬅️ منوی اصلی", callback_data="menu:main")]]
    )
