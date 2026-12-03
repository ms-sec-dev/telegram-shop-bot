"""تنظیمات برنامه از متغیرهای محیطی."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _ids(name: str) -> tuple[int, ...]:
    raw = os.getenv(name, "")
    return tuple(int(part) for part in raw.replace(" ", "").split(",") if part)


@dataclass(frozen=True)
class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    admin_ids: tuple[int, ...] = field(default_factory=lambda: _ids("ADMIN_IDS"))
    db_path: str = os.getenv("DB_PATH", "shop.db")

    base_url: str = os.getenv("BASE_URL", "http://localhost:8000").rstrip("/")
    web_host: str = os.getenv("WEB_HOST", "0.0.0.0")
    web_port: int = int(os.getenv("WEB_PORT", "8000"))

    secret_key: str = os.getenv("SECRET_KEY", "change-me-in-production")
    admin_username: str = os.getenv("ADMIN_USERNAME", "admin")
    admin_password: str = os.getenv("ADMIN_PASSWORD", "admin")

    zarinpal_merchant_id: str = os.getenv("ZARINPAL_MERCHANT_ID", "")
    zarinpal_sandbox: bool = _bool("ZARINPAL_SANDBOX", True)

    telegram_proxy: str = os.getenv("TELEGRAM_PROXY", "")
    currency: str = os.getenv("CURRENCY", "تومان")


settings = Settings()


def db_path() -> str:
    return os.getenv("DB_PATH", settings.db_path)
