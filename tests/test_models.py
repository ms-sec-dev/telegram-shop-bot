import pytest

from app.db import init_db
from app.models import (
    cart_add,
    cart_items,
    cart_set_qty,
    cart_totals,
    create_coupon,
    create_order,
    get_coupon,
    get_order,
    list_products,
    set_order_status,
    stats,
    upsert_user,
    user_orders,
)

pytestmark = pytest.mark.asyncio


async def test_seed_products(temp_db):
    await init_db()
    products = await list_products()
    assert len(products) == 4
    assert products[0]["price"] > 0


async def test_cart_flow(temp_db):
    await init_db()
    product = (await list_products())[0]
    await cart_add(1, product["id"])
    await cart_add(1, product["id"])
    items = await cart_items(1)
    assert items[0]["qty"] == 2

    await cart_set_qty(1, product["id"], 5)
    total, count = await cart_totals(1)
    assert count == 5
    assert total == product["price"] * 5

    await cart_set_qty(1, product["id"], 0)
    assert await cart_items(1) == []


async def test_order_with_coupon(temp_db):
    await init_db()
    product = (await list_products())[0]
    items = [{"product_id": product["id"], "title": product["title"], "price": product["price"], "qty": 2}]
    subtotal = product["price"] * 2
    order = await create_order(7, items, "تهران، خیابان ولیعصر", "09120000000", subtotal, subtotal // 10, "WELCOME10")

    assert order["code"].startswith("SH-")
    assert order["total"] == subtotal - subtotal // 10
    assert len(order["items"]) == 1

    await set_order_status(order["id"], "paid", "123456")
    updated = await get_order(order["id"])
    assert updated["status"] == "paid"
    assert updated["ref_id"] == "123456"

    orders = await user_orders(7)
    assert orders[0]["id"] == order["id"]


async def test_coupon_and_stats(temp_db):
    await init_db()
    await create_coupon("TEST20", 20, 5)
    coupon = await get_coupon("test20")
    assert coupon["percent"] == 20

    await upsert_user(11, "کاربر تست", "tester")
    data = await stats()
    assert data["users"] == 1
    assert data["products"] == 4
