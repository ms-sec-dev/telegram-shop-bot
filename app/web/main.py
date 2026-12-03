"""اپلیکیشن FastAPI: پنل مدیریت + کال‌بک پرداخت."""

import hmac
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.db import init_db
from app.models import (
    create_coupon,
    create_product,
    get_order,
    get_order_by_authority,
    list_coupons,
    list_orders,
    list_products,
    set_order_status,
    stats,
    update_product,
)
from app.payments import Zarinpal
from app.utils import STATUS_LABELS, money, status_badge, status_label
from app.web.auth import COOKIE_NAME, MAX_AGE, create_token, read_token

log = logging.getLogger(__name__)
BASE_DIR = Path(__file__).parent

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
templates.env.globals.update(
    money=money,
    status_label=status_label,
    status_badge=status_badge,
    statuses=STATUS_LABELS,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    app.state.bot = None
    if settings.bot_token:
        from app.bot.main import build_bot

        app.state.bot = build_bot()
    yield
    if app.state.bot:
        await app.state.bot.session.close()


app = FastAPI(title="پنل فروشگاه", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


def current_user(request: Request) -> str | None:
    return read_token(request.cookies.get(COOKIE_NAME))


def require_user(request: Request) -> str:
    user = current_user(request)
    if not user:
        raise HTTPException(status_code=307, headers={"Location": "/login"})
    return user


def render(request: Request, name: str, **context) -> HTMLResponse:
    context.setdefault("user", current_user(request))
    return templates.TemplateResponse(request=request, name=name, context=context)


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return render(request, "login.html", error=None)


@app.post("/login")
async def login(request: Request, username: str = Form(""), password: str = Form("")):
    ok_user = hmac.compare_digest(username, settings.admin_username)
    ok_pass = hmac.compare_digest(password, settings.admin_password)
    if not (ok_user and ok_pass):
        return render(request, "login.html", error="نام کاربری یا رمز عبور اشتباه است.")
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(
        COOKIE_NAME, create_token(username), max_age=MAX_AGE, httponly=True, samesite="lax"
    )
    return response


@app.get("/logout")
async def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(COOKIE_NAME)
    return response


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, user: str = Depends(require_user)):
    data = await stats()
    recent = await list_orders(limit=8)
    return render(request, "dashboard.html", stats=data, orders=recent)


@app.get("/orders", response_class=HTMLResponse)
async def orders_page(request: Request, status: str = "", user: str = Depends(require_user)):
    orders = await list_orders(status=status or None)
    return render(request, "orders.html", orders=orders, active=status)


@app.get("/orders/{order_id}", response_class=HTMLResponse)
async def order_page(request: Request, order_id: int, user: str = Depends(require_user)):
    order = await get_order(order_id)
    if not order:
        raise HTTPException(404, "سفارش پیدا نشد")
    return render(request, "order_detail.html", order=order)


@app.post("/orders/{order_id}/status")
async def change_status(
    order_id: int, status: str = Form(...), user: str = Depends(require_user)
):
    if status not in STATUS_LABELS:
        raise HTTPException(400, "وضعیت نامعتبر")
    await set_order_status(order_id, status)
    return RedirectResponse(f"/orders/{order_id}", status_code=303)


@app.get("/products", response_class=HTMLResponse)
async def products_page(request: Request, user: str = Depends(require_user)):
    products = await list_products(active_only=False)
    return render(request, "products.html", products=products)


@app.get("/products/new", response_class=HTMLResponse)
async def new_product_page(request: Request, user: str = Depends(require_user)):
    return render(request, "product_form.html", product=None)


@app.post("/products/new")
async def new_product(
    title: str = Form(...),
    price: int = Form(...),
    description: str = Form(""),
    stock: int = Form(0),
    photo_url: str = Form(""),
    user: str = Depends(require_user),
):
    await create_product(title, price, description, stock, photo_url)
    return RedirectResponse("/products", status_code=303)


@app.get("/products/{product_id}", response_class=HTMLResponse)
async def edit_product_page(
    request: Request, product_id: int, user: str = Depends(require_user)
):
    products = [p for p in await list_products(active_only=False) if p["id"] == product_id]
    if not products:
        raise HTTPException(404, "محصول پیدا نشد")
    return render(request, "product_form.html", product=products[0])


@app.post("/products/{product_id}")
async def edit_product(
    product_id: int,
    title: str = Form(...),
    price: int = Form(...),
    description: str = Form(""),
    stock: int = Form(0),
    photo_url: str = Form(""),
    is_active: str = Form("0"),
    user: str = Depends(require_user),
):
    await update_product(
        product_id,
        title=title,
        price=price,
        description=description,
        stock=stock,
        photo_url=photo_url,
        is_active=1 if is_active == "1" else 0,
    )
    return RedirectResponse("/products", status_code=303)


@app.get("/coupons", response_class=HTMLResponse)
async def coupons_page(request: Request, user: str = Depends(require_user)):
    return render(request, "coupons.html", coupons=await list_coupons())


@app.post("/coupons")
async def new_coupon(
    code: str = Form(...),
    percent: int = Form(...),
    max_uses: int = Form(0),
    user: str = Depends(require_user),
):
    if not 1 <= percent <= 100:
        raise HTTPException(400, "درصد تخفیف باید بین ۱ تا ۱۰۰ باشد")
    await create_coupon(code.strip(), percent, max_uses)
    return RedirectResponse("/coupons", status_code=303)


@app.get("/payment/callback", response_class=HTMLResponse)
async def payment_callback(
    request: Request, Authority: str = "", Status: str = ""
):
    order = await get_order_by_authority(Authority) if Authority else None
    if not order:
        return render(request, "payment_result.html", ok=False, message="سفارش یافت نشد.")

    if Status != "OK":
        return render(
            request, "payment_result.html", ok=False, message="پرداخت لغو شد یا ناموفق بود."
        )

    gateway = Zarinpal(settings.zarinpal_merchant_id, settings.zarinpal_sandbox)
    result = await gateway.verify(order["total"], Authority)
    if not result.ok:
        return render(
            request, "payment_result.html", ok=False, message=result.message or "تایید پرداخت ناموفق بود."
        )

    await set_order_status(order["id"], "paid", result.ref_id)
    bot = request.app.state.bot
    if bot:
        try:
            await bot.send_message(
                order["user_id"],
                f"✅ پرداخت سفارش <b>{order['code']}</b> با موفقیت انجام شد.\n"
                f"کد رهگیری: <code>{result.ref_id}</code>\n"
                "سفارش شما در حال آماده‌سازی است.",
            )
        except Exception as exc:  # noqa: BLE001
            log.warning("notify user failed: %s", exc)

    return render(
        request,
        "payment_result.html",
        ok=True,
        message=f"پرداخت با موفقیت انجام شد. کد رهگیری: {result.ref_id}",
        order=order,
    )


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
