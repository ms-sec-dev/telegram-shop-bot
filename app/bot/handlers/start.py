"""شروع، راهنما و منوی اصلی."""

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards import main_menu
from app.config import settings

router = Router(name="start")


def welcome(name: str) -> str:
    return (
        f"سلام {name} 👋\n"
        "به <b>فروشگاه نمونه</b> خوش آمدید.\n\n"
        "• محصولات را ببینید و به سبد اضافه کنید\n"
        "• با کد تخفیف ارزان‌تر بخرید\n"
        "• پرداخت آنلاین و پیگیری سفارش\n\n"
        "از منوی زیر انتخاب کنید:"
    )


@router.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(welcome(message.from_user.first_name), reply_markup=main_menu())


@router.message(Command("help"))
async def help_command(message: Message) -> None:
    await message.answer(
        "<b>راهنما</b>\n\n"
        "/start — منوی اصلی\n"
        "/help — همین راهنما\n"
        "/id — نمایش آیدی عددی شما\n\n"
        "برای خرید: محصولات ← افزودن به سبد ← ثبت سفارش ← پرداخت آنلاین"
    )


@router.message(Command("id"))
async def show_id(message: Message) -> None:
    await message.answer(f"آیدی عددی شما: <code>{message.from_user.id}</code>")


@router.callback_query(F.data == "menu:main")
async def back_to_main(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        welcome(callback.from_user.first_name), reply_markup=main_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "menu:about")
async def about(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "<b>درباره فروشگاه نمونه</b>\n\n"
        "این ربات یک نمونه‌کار کامل است: کاتالوگ، سبد خرید، کد تخفیف، "
        "درگاه پرداخت زرین‌پال، پیگیری سفارش و پنل مدیریت وب.\n\n"
        f"پشتیبانی: @{(settings.admin_username or 'admin')}",
        reply_markup=main_menu(),
    )
    await callback.answer()
