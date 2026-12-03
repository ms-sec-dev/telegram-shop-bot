"""دستورهای مدیریتی داخل ربات."""

import asyncio
import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import Message

from app.config import settings
from app.models import all_user_ids, list_orders, stats
from app.utils import money, status_badge

log = logging.getLogger(__name__)
router = Router(name="admin")


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


@router.message(Command("stats"))
async def show_stats(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return
    data = await stats()
    await message.answer(
        "📊 <b>آمار فروشگاه</b>\n\n"
        f"سفارش‌ها: {data['orders_total']} (امروز: {data['orders_today']})\n"
        f"در انتظار پرداخت: {data['pending']}\n"
        f"درآمد: {money(data['revenue'])}\n"
        f"کاربران: {data['users']}\n"
        f"محصولات فعال: {data['products']}"
    )


@router.message(Command("orders"))
async def recent_orders(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return
    orders = await list_orders(limit=10)
    if not orders:
        await message.answer("سفارشی ثبت نشده است.")
        return
    text = "\n".join(
        f"{order['code']} — {status_badge(order['status'])} — {money(order['total'])}"
        for order in orders
    )
    await message.answer(f"🧾 <b>آخرین سفارش‌ها</b>\n\n{text}")


@router.message(Command("broadcast"))
async def broadcast(message: Message, bot: Bot) -> None:
    if not is_admin(message.from_user.id):
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("فرمت: <code>/broadcast متن پیام</code>")
        return

    text = parts[1]
    users = await all_user_ids()
    sent = 0
    for user_id in users:
        try:
            await bot.send_message(user_id, text)
            sent += 1
        except Exception:  # noqa: BLE001
            continue
        await asyncio.sleep(0.05)
    await message.answer(f"✅ پیام برای {sent} کاربر از {len(users)} ارسال شد.")
