"""توابع کمکی مشترک."""

from app.config import settings

STATUS_LABELS = {
    "pending": "در انتظار پرداخت",
    "paid": "پرداخت‌شده",
    "processing": "در حال آماده‌سازی",
    "shipped": "ارسال‌شده",
    "delivered": "تحویل‌شده",
    "canceled": "لغو‌شده",
}

STATUS_EMOJI = {
    "pending": "⏳",
    "paid": "💳",
    "processing": "📦",
    "shipped": "🚚",
    "delivered": "✅",
    "canceled": "❌",
}


def money(value: int) -> str:
    return f"{value:,} {settings.currency}"


def status_label(status: str) -> str:
    return STATUS_LABELS.get(status, status)


def status_badge(status: str) -> str:
    return f"{STATUS_EMOJI.get(status, '•')} {status_label(status)}"
