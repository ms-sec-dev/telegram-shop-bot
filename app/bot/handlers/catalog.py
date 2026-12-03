"""نمایش محصولات."""

from aiogram import F, Router
from aiogram.types import CallbackQuery

from app.bot.keyboards import catalog, product_card
from app.models import cart_add, get_product, list_products
from app.utils import money

router = Router(name="catalog")


@router.callback_query(F.data == "menu:catalog")
async def show_catalog(callback: CallbackQuery) -> None:
    products = await list_products()
    if not products:
        await callback.message.edit_text("در حال حاضر محصولی موجود نیست.")
        await callback.answer()
        return
    await callback.message.edit_text(
        "🛍 <b>محصولات موجود</b>\nبرای دیدن جزئیات روی هر محصول بزنید:",
        reply_markup=catalog(products),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("prod:"))
async def show_product(callback: CallbackQuery) -> None:
    product = await get_product(int(callback.data.split(":")[1]))
    if not product or not product["is_active"]:
        await callback.answer("این محصول موجود نیست.", show_alert=True)
        return
    stock = "ناموجود" if product["stock"] <= 0 else f"{product['stock']} عدد"
    text = (
        f"<b>{product['title']}</b>\n\n"
        f"{product['description'] or '—'}\n\n"
        f"💰 قیمت: <b>{money(product['price'])}</b>\n"
        f"📦 موجودی: {stock}"
    )
    await callback.message.edit_text(text, reply_markup=product_card(product))
    await callback.answer()


@router.callback_query(F.data.startswith("add:"))
async def add_product(callback: CallbackQuery) -> None:
    product = await get_product(int(callback.data.split(":")[1]))
    if not product or not product["is_active"]:
        await callback.answer("این محصول موجود نیست.", show_alert=True)
        return
    await cart_add(callback.from_user.id, product["id"])
    await callback.answer(f"«{product['title']}» به سبد اضافه شد ✅")


@router.callback_query(F.data == "noop")
async def noop(callback: CallbackQuery) -> None:
    await callback.answer()
