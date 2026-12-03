# 🛍 فروشگاه تلگرام — ربات + درگاه پرداخت + پنل مدیریت

یک فروشگاه کامل و آماده‌ی توسعه برای تلگرام: کاتالوگ محصول، سبد خرید، کد تخفیف،
پرداخت آنلاین با **زرین‌پال**، پیگیری سفارش و **پنل مدیریت وب**.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![aiogram](https://img.shields.io/badge/aiogram-3.x-2CA5E0)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/tests-12%20passed-brightgreen)
![License](https://img.shields.io/badge/license-MIT-blue)

## 📸 تصاویر پنل

| داشبورد | سفارش‌ها |
| --- | --- |
| ![داشبورد](docs/screenshots/panel-dashboard.png) | ![سفارش‌ها](docs/screenshots/panel-orders.png) |

| جزئیات سفارش | محصولات |
| --- | --- |
| ![جزئیات سفارش](docs/screenshots/panel-order-detail.png) | ![محصولات](docs/screenshots/panel-products.png) |

| کدهای تخفیف | ورود ادمین |
| --- | --- |
| ![کدهای تخفیف](docs/screenshots/panel-coupons.png) | ![ورود](docs/screenshots/panel-login.png) |

## ✨ امکانات

**داخل ربات**

- کاتالوگ محصولات با کارت محصول، قیمت و موجودی
- سبد خرید با افزایش/کاهش تعداد و حذف آیتم
- کد تخفیف درصدی با محدودیت تعداد استفاده
- ثبت سفارش با آدرس و شماره تماس (FSM)
- پرداخت آنلاین زرین‌پال و تایید خودکار پس از بازگشت از درگاه
- پیگیری سفارش با وضعیت‌های `در انتظار پرداخت` تا `تحویل‌شده`
- اعلان سفارش جدید برای ادمین، آمار فروش و پیام همگانی

**پنل مدیریت وب**

- ورود ادمین با کوکی امضاشده (itsdangerous)
- داشبورد آماری: فروش، سفارش‌های امروز، کاربران، سفارش‌های معوق
- مدیریت سفارش‌ها: فیلتر بر اساس وضعیت و تغییر وضعیت
- مدیریت محصولات: افزودن، ویرایش، موجودی، فعال/غیرفعال کردن
- مدیریت کدهای تخفیف
- صفحه نتیجه پرداخت برای کاربر

## 🧱 معماری

```
telegram-shop-bot/
├── app/
│   ├── config.py          # تنظیمات از .env
│   ├── db.py              # اتصال SQLite و ساخت جدول‌ها
│   ├── models.py          # لایه کوئری‌ها (محصول، سبد، سفارش، کوپن)
│   ├── payments.py        # کلاینت زرین‌پال (API v4)
│   ├── utils.py           # برچسب وضعیت و قالب مبلغ
│   ├── bot/
│   │   ├── main.py        # ساخت Dispatcher و میدل‌ور ثبت کاربر
│   │   ├── keyboards.py
│   │   └── handlers/      # start, catalog, cart, checkout, orders, admin
│   └── web/
│       ├── main.py        # FastAPI: پنل + کال‌بک پرداخت
│       ├── auth.py
│       ├── templates/     # Jinja2 (RTL)
│       └── static/style.css
├── tests/                 # pytest (مدل‌ها، درگاه، وب)
├── run_bot.py             # اجرای ربات
├── run_web.py             # اجرای پنل وب
├── Dockerfile
└── docker-compose.yml
```

ربات و پنل وب هر دو به یک دیتابیس SQLite مشترک وصل می‌شوند؛ به همین دلیل
سفارش‌های ثبت‌شده در ربات بلافاصله در پنل دیده می‌شوند.

## 🚀 راه‌اندازی

**پیش‌نیاز:** Python 3.10+ و یک ربات از [@BotFather](https://t.me/BotFather)

```bash
git clone https://github.com/ms-sec-dev/telegram-shop-bot.git
cd telegram-shop-bot

python -m venv .venv
source .venv/bin/activate        # ویندوز: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # مقادیر را داخل .env بگذارید

python run_bot.py                # ترمینال اول
python run_web.py                # ترمینال دوم → http://localhost:8000
```

**با Docker**

```bash
cp .env.example .env
docker compose up --build
```

## ⚙️ تنظیمات

| متغیر | توضیح |
| --- | --- |
| `BOT_TOKEN` | توکن ربات تلگرام |
| `ADMIN_IDS` | آیدی عددی ادمین‌ها، جداشده با کاما |
| `DB_PATH` | مسیر فایل SQLite |
| `BASE_URL` | آدرس عمومی سرور؛ کال‌بک پرداخت روی `<BASE_URL>/payment/callback` ثبت می‌شود |
| `SECRET_KEY` | کلید امضای کوکی پنل (حتماً عوض کنید) |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | ورود پنل وب |
| `ZARINPAL_MERCHANT_ID` | مرچنت‌کد زرین‌پال؛ خالی = حالت نمایشی بدون پرداخت |
| `ZARINPAL_SANDBOX` | `true` برای محیط تست زرین‌پال |

آیدی عددی خودتان را با دستور `/id` داخل ربات بگیرید.

## 💳 جریان پرداخت

```
کاربر                ربات                     زرین‌پال            پنل وب
  │  ثبت سفارش ────────▶│                          │                  │
  │                     │── payment/request ──────▶│                  │
  │◀── لینک پرداخت ─────│                          │                  │
  │  پرداخت ───────────────────────────────────────▶│                  │
  │                     │                          │── callback ─────▶│
  │                     │◀────────── تایید و پیام ─────────────────────│
```

1. ربات سفارش را با وضعیت `pending` می‌سازد و `authority` را ذخیره می‌کند.
2. کاربر در درگاه پرداخت می‌کند؛ زرین‌پال به `BASE_URL/payment/callback` برمی‌گردد.
3. پنل وب پرداخت را `verify` می‌کند، وضعیت را `paid` می‌کند و به کاربر پیام می‌دهد.

## 🧪 تست

```bash
pip install -r requirements-dev.txt
pytest -q
```

پوشش فعلی: منطق سبد و سفارش، کد تخفیف، آمار، کلاینت زرین‌پال (با شبیه‌سازی پاسخ درگاه)
و مسیرهای پنل وب (ورود، داشبورد، ساخت محصول، کال‌بک نامعتبر).

## 🗺 نقشه راه

- ارسال عکس محصول در ربات
- اتصال به پیامک برای تایید سفارش
- گزارش اکسل از سفارش‌ها
- چند ادمین با سطح دسترسی
- وب‌هوک تلگرام به‌جای Polling

## 📄 مجوز

MIT — استفاده در پروژه‌های شخصی و تجاری آزاد است.
