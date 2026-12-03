"""ساخت و اجرای ربات تلگرام."""

import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware, Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import TelegramObject, User

from app.bot.handlers import admin, cart, catalog, checkout, orders, start
from app.config import settings
from app.db import init_db
from app.models import upsert_user

log = logging.getLogger(__name__)


class UserSyncMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        if user and not user.is_bot:
            await upsert_user(user.id, user.full_name, user.username)
        return await handler(event, data)


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    middleware = UserSyncMiddleware()
    dp.message.middleware(middleware)
    dp.callback_query.middleware(middleware)
    dp.include_routers(
        start.router,
        catalog.router,
        cart.router,
        checkout.router,
        orders.router,
        admin.router,
    )
    return dp


def build_bot() -> Bot:
    session = (
        AiohttpSession(proxy=settings.telegram_proxy)
        if settings.telegram_proxy
        else None
    )
    return Bot(
        token=settings.bot_token,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


async def run() -> None:
    if not settings.bot_token:
        raise SystemExit("BOT_TOKEN تنظیم نشده است. فایل .env را بسازید.")
    await init_db()
    bot = build_bot()
    dp = build_dispatcher()
    log.info("ربات فروشگاه در حال اجراست...")
    await dp.start_polling(bot)
