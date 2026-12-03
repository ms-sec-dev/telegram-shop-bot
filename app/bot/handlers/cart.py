"""سبد خرید و کد تخفیف."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards import back_to_main, cart as cart_keyboard
from app.models import cart_clear, cart_items, cart_remove, cart_set_qty, get_coupon
from app.utils import money

router = Router(name="cart")


class CouponFlow(StatesGroup):
    code = State()


def totals(items: list[dict], percent: int) -> tuple[int, int, int]:
    subtotal = sum(item["price"] * item["qty"] for item in items)
    discount = subtotal * percent // 100
    return subtotal, discount, subtotal - discount


async def render_cart(user_id: int, state: FSMContext) -> tuple[str, object]:
    items = await cart_items(user_id)
    data = await state.get_data()
    percent = int(data.get("coupon_percent", 0))

    if not items:
        return (
            "🛒 سبد خرید شما خالی است.\nاز بخش محصولات چیزی انتخاب کنید.",
            cart_keyboard([], False),
        )

    subtotal, discount, total = totals(items, percent)
    lines = [f"• {i['title']} × {i['qty']} = {money(i['price'] * i['qty'])}" for i in items]
    text = "🛒 <b>سبد خرید</b>\n\n" + "\n".join(lines) + f"\n\nجمع: {money(subtotal)}"
    if percent:
        text += (
            f"\n🎟 تخفیف {percent}٪: −{money(discount)}"
            f"\n<b>قابل پرداخت: {money(total)}</b>"
        )
    return text, cart_keyboard(items, has_discount=bool(percent))


@router.callback_query(F.data == "menu:cart")
async def show_cart(callback: CallbackQuery, state: FSMContext) -> None:
    text, keyboard = await render_cart(callback.from_user.id, state)
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("cart:inc:"))
async def increase(callback: CallbackQuery, state: FSMContext) -> None:
    product_id = int(callback.data.split(":")[2])
    items = {item["product_id"]: item for item in await cart_items(callback.from_user.id)}
    current = items.get(product_id, {}).get("qty", 0)
    await cart_set_qty(callback.from_user.id, product_id, current + 1)
    text, keyboard = await render_cart(callback.from_user.id, state)
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("cart:dec:"))
async def decrease(callback: CallbackQuery, state: FSMContext) -> None:
    product_id = int(callback.data.split(":")[2])
    items = {item["product_id"]: item for item in await cart_items(callback.from_user.id)}
    current = items.get(product_id, {}).get("qty", 0)
    await cart_set_qty(callback.from_user.id, product_id, current - 1)
    text, keyboard = await render_cart(callback.from_user.id, state)
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("cart:del:"))
async def delete_item(callback: CallbackQuery, state: FSMContext) -> None:
    await cart_remove(callback.from_user.id, int(callback.data.split(":")[2]))
    text, keyboard = await render_cart(callback.from_user.id, state)
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer("حذف شد")


@router.callback_query(F.data == "cart:clear")
async def clear(callback: CallbackQuery, state: FSMContext) -> None:
    await cart_clear(callback.from_user.id)
    await state.update_data(coupon_percent=0, coupon_code="")
    text, keyboard = await render_cart(callback.from_user.id, state)
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer("سبد خالی شد")


@router.callback_query(F.data == "cart:coupon")
async def ask_coupon(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(CouponFlow.code)
    await callback.message.edit_text(
        "🎟 کد تخفیف خود را ارسال کنید.\nبرای انصراف /cancel را بزنید.",
        reply_markup=back_to_main(),
    )
    await callback.answer()


@router.message(CouponFlow.code, F.text)
async def apply_coupon(message: Message, state: FSMContext) -> None:
    code = message.text.strip().upper()
    coupon = await get_coupon(code)
    if not coupon or (coupon["max_uses"] and coupon["used"] >= coupon["max_uses"]):
        await message.answer("❌ این کد تخفیف معتبر نیست یا منقضی شده است.")
        return
    await state.update_data(coupon_code=code, coupon_percent=coupon["percent"])
    await state.set_state(None)
    text, keyboard = await render_cart(message.from_user.id, state)
    await message.answer(f"✅ کد تخفیف {coupon['percent']}٪ اعمال شد.")
    await message.answer(text, reply_markup=keyboard)
