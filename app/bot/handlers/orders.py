"""پیگیری سفارش‌ها."""

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from app.bot.keyboards import back_to_main
from app.models import get_order, user_orders
from app.utils import money, status_badge

router = Router(name="orders")


@router.callback_query(F.data == "menu:orders")
async def list_orders(callback: CallbackQuery) -> None:
    orders = await user_orders(callback.from_user.id)
    if not orders:
        await callback.message.edit_text(
            "📦 هنوز سفارشی ثبت نکرده‌اید.", reply_markup=back_to_main()
        )
        await callback.answer()
        return

    rows = [
        [
            InlineKeyboardButton(
                text=f"{order['code']} — {status_badge(order['status'])}",
                callback_data=f"order:{order['id']}",
            )
        ]
        for order in orders
    ]
    rows.append([InlineKeyboardButton(text="⬅️ منوی اصلی", callback_data="menu:main")])
    await callback.message.edit_text(
        "📦 <b>سفارش‌های شما</b>\nبرای دیدن جزئیات روی هر سفارش بزنید:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("order:"))
async def order_detail(callback: CallbackQuery) -> None:
    order = await get_order(int(callback.data.split(":")[1]))
    if not order or order["user_id"] != callback.from_user.id:
        await callback.answer("سفارش پیدا نشد.", show_alert=True)
        return

    lines = [f"• {item['title']} × {item['qty']}" for item in order["items"]]
    text = (
        f"🧾 <b>سفارش {order['code']}</b>\n"
        f"وضعیت: {status_badge(order['status'])}\n"
        f"تاریخ: {order['created_at']}\n\n"
        + "\n".join(lines)
        + f"\n\nجمع: {money(order['subtotal'])}"
    )
    if order["discount"]:
        text += f"\nتخفیف: −{money(order['discount'])}"
    text += f"\n<b>مبلغ: {money(order['total'])}</b>"
    if order["ref_id"]:
        text += f"\nکد رهگیری پرداخت: <code>{order['ref_id']}</code>"
    text += f"\n\n📍 {order['address']}"

    await callback.message.edit_text(text, reply_markup=back_to_main())
    await callback.answer()
