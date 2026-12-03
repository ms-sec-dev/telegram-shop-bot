"""ثبت سفارش و هدایت به درگاه پرداخت."""

import logging
import re

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards import main_menu, pay
from app.config import settings
from app.models import (
    cart_clear,
    cart_items,
    create_order,
    set_order_authority,
    set_user_phone,
    use_coupon,
)
from app.payments import Zarinpal
from app.utils import money

log = logging.getLogger(__name__)
router = Router(name="checkout")


class CheckoutFlow(StatesGroup):
    address = State()
    phone = State()


@router.callback_query(F.data == "cart:checkout")
async def begin(callback: CallbackQuery, state: FSMContext) -> None:
    items = await cart_items(callback.from_user.id)
    if not items:
        await callback.answer("سبد خرید خالی است.", show_alert=True)
        return
    await state.set_state(CheckoutFlow.address)
    await callback.message.edit_text(
        "📍 <b>آدرس تحویل</b>\n\n"
        "استان، شهر، خیابان و پلاک را ارسال کنید.\n"
        "برای انصراف /cancel"
    )
    await callback.answer()


@router.message(CheckoutFlow.address, F.text)
async def take_address(message: Message, state: FSMContext) -> None:
    address = message.text.strip()
    if len(address) < 10:
        await message.answer("آدرس خیلی کوتاه است. لطفاً آدرس کامل را بنویسید.")
        return
    await state.update_data(address=address)
    await state.set_state(CheckoutFlow.phone)
    await message.answer("📱 <b>شماره تماس</b>\nشماره موبایل خود را ارسال کنید:")


@router.message(CheckoutFlow.phone, F.text)
async def finish(message: Message, state: FSMContext, bot: Bot) -> None:
    phone = re.sub(r"\D", "", message.text)
    if len(phone) < 10:
        await message.answer("شماره تماس معتبر نیست. دوباره ارسال کنید:")
        return

    data = await state.get_data()
    items = await cart_items(message.from_user.id)
    if not items:
        await state.clear()
        await message.answer("سبد خرید خالی شد.", reply_markup=main_menu())
        return

    for item in items:
        if item["stock"] and item["qty"] > item["stock"]:
            await state.clear()
            await message.answer(
                f"متاسفانه از «{item['title']}» فقط {item['stock']} عدد موجود است.",
                reply_markup=main_menu(),
            )
            return

    percent = int(data.get("coupon_percent", 0))
    coupon = data.get("coupon_code", "")
    subtotal = sum(item["price"] * item["qty"] for item in items)
    discount = subtotal * percent // 100

    order = await create_order(
        user_id=message.from_user.id,
        items=items,
        address=data.get("address", ""),
        phone=phone,
        subtotal=subtotal,
        discount=discount,
        coupon=coupon,
    )
    await cart_clear(message.from_user.id)
    await set_user_phone(message.from_user.id, phone)
    if coupon:
        await use_coupon(coupon)
    await state.clear()

    summary = (
        f"🧾 <b>سفارش {order['code']}</b>\n\n"
        + "\n".join(
            f"• {item['title']} × {item['qty']}" for item in order["items"]
        )
        + f"\n\nجمع: {money(order['subtotal'])}"
    )
    if order["discount"]:
        summary += f"\nتخفیف: −{money(order['discount'])}"
    summary += f"\n<b>قابل پرداخت: {money(order['total'])}</b>"

    if settings.zarinpal_merchant_id:
        gateway = Zarinpal(settings.zarinpal_merchant_id, settings.zarinpal_sandbox)
        result = await gateway.request(
            amount_toman=order["total"],
            description=f"سفارش {order['code']}",
            callback_url=f"{settings.base_url}/payment/callback",
            mobile=phone,
        )
        if result.ok:
            await set_order_authority(order["id"], result.authority)
            await message.answer(
                summary + "\n\nبرای تکمیل خرید روی دکمه پرداخت بزنید:",
                reply_markup=pay(result.url),
            )
        else:
            await message.answer(
                summary + f"\n\n⚠️ اتصال به درگاه ناموفق بود: {result.message}\n"
                "سفارش شما ذخیره شد؛ پشتیبانی با شما تماس می‌گیرد.",
                reply_markup=main_menu(),
            )
    else:
        await message.answer(
            summary + "\n\n⚠️ درگاه پرداخت هنوز پیکربندی نشده است (حالت نمایشی).",
            reply_markup=main_menu(),
        )

    for admin_id in settings.admin_ids:
        try:
            await bot.send_message(
                admin_id,
                f"🔔 <b>سفارش جدید {order['code']}</b>\n"
                f"کاربر: {message.from_user.full_name} (@{message.from_user.username or '—'})\n"
                f"مبلغ: {money(order['total'])}\n"
                f"تلفن: {phone}\n"
                f"آدرس: {order['address']}",
            )
        except Exception as exc:  # noqa: BLE001
            log.warning("notify admin %s failed: %s", admin_id, exc)


@router.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("لغو شد.", reply_markup=main_menu())
