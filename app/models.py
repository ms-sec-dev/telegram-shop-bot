"""همه کوئری‌های دیتابیس در یک لایه."""

from typing import Any

import aiosqlite

from app.db import connect


def _row(row: aiosqlite.Row | None) -> dict[str, Any] | None:
    return dict(row) if row else None


async def upsert_user(user_id: int, full_name: str, username: str | None) -> None:
    async with connect() as db:
        await db.execute(
            """
            INSERT INTO users (user_id, full_name, username) VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET full_name = excluded.full_name,
                                               username = excluded.username
            """,
            (user_id, full_name, username or ""),
        )
        await db.commit()


async def set_user_phone(user_id: int, phone: str) -> None:
    async with connect() as db:
        await db.execute("UPDATE users SET phone = ? WHERE user_id = ?", (phone, user_id))
        await db.commit()


async def all_user_ids() -> list[int]:
    async with connect() as db:
        cursor = await db.execute("SELECT user_id FROM users")
        return [row["user_id"] for row in await cursor.fetchall()]


async def list_products(active_only: bool = True) -> list[dict[str, Any]]:
    query = "SELECT * FROM products"
    if active_only:
        query += " WHERE is_active = 1"
    query += " ORDER BY id"
    async with connect() as db:
        cursor = await db.execute(query)
        return [dict(row) for row in await cursor.fetchall()]


async def get_product(product_id: int) -> dict[str, Any] | None:
    async with connect() as db:
        cursor = await db.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        return _row(await cursor.fetchone())


async def create_product(title: str, price: int, description: str = "", stock: int = 0, photo_url: str = "") -> int:
    async with connect() as db:
        cursor = await db.execute(
            "INSERT INTO products (title, price, description, stock, photo_url) VALUES (?, ?, ?, ?, ?)",
            (title, price, description, stock, photo_url),
        )
        await db.commit()
        return cursor.lastrowid


async def update_product(product_id: int, **fields: Any) -> None:
    allowed = {"title", "price", "description", "stock", "photo_url", "is_active"}
    data = {key: value for key, value in fields.items() if key in allowed}
    if not data:
        return
    assignments = ", ".join(f"{key} = ?" for key in data)
    async with connect() as db:
        await db.execute(
            f"UPDATE products SET {assignments} WHERE id = ?",
            (*data.values(), product_id),
        )
        await db.commit()


async def cart_add(user_id: int, product_id: int, qty: int = 1) -> None:
    async with connect() as db:
        await db.execute(
            """
            INSERT INTO cart (user_id, product_id, qty) VALUES (?, ?, ?)
            ON CONFLICT(user_id, product_id) DO UPDATE SET qty = qty + excluded.qty
            """,
            (user_id, product_id, qty),
        )
        await db.commit()


async def cart_set_qty(user_id: int, product_id: int, qty: int) -> None:
    async with connect() as db:
        if qty <= 0:
            await db.execute(
                "DELETE FROM cart WHERE user_id = ? AND product_id = ?",
                (user_id, product_id),
            )
        else:
            await db.execute(
                "UPDATE cart SET qty = ? WHERE user_id = ? AND product_id = ?",
                (qty, user_id, product_id),
            )
        await db.commit()


async def cart_remove(user_id: int, product_id: int) -> None:
    await cart_set_qty(user_id, product_id, 0)


async def cart_clear(user_id: int) -> None:
    async with connect() as db:
        await db.execute("DELETE FROM cart WHERE user_id = ?", (user_id,))
        await db.commit()


async def cart_items(user_id: int) -> list[dict[str, Any]]:
    async with connect() as db:
        cursor = await db.execute(
            """
            SELECT c.product_id, c.qty, p.title, p.price, p.stock
            FROM cart c JOIN products p ON p.id = c.product_id
            WHERE c.user_id = ? AND p.is_active = 1
            ORDER BY c.product_id
            """,
            (user_id,),
        )
        return [dict(row) for row in await cursor.fetchall()]


async def cart_totals(user_id: int) -> tuple[int, int]:
    items = await cart_items(user_id)
    return sum(item["price"] * item["qty"] for item in items), sum(
        item["qty"] for item in items
    )


async def get_coupon(code: str) -> dict[str, Any] | None:
    async with connect() as db:
        cursor = await db.execute(
            "SELECT * FROM coupons WHERE code = ? AND is_active = 1", (code.upper(),)
        )
        return _row(await cursor.fetchone())


async def use_coupon(code: str) -> None:
    async with connect() as db:
        await db.execute("UPDATE coupons SET used = used + 1 WHERE code = ?", (code,))
        await db.commit()


async def list_coupons() -> list[dict[str, Any]]:
    async with connect() as db:
        cursor = await db.execute("SELECT * FROM coupons ORDER BY code")
        return [dict(row) for row in await cursor.fetchall()]


async def create_coupon(code: str, percent: int, max_uses: int = 0) -> None:
    async with connect() as db:
        await db.execute(
            "INSERT OR REPLACE INTO coupons (code, percent, max_uses, used, is_active) VALUES (?, ?, ?, 0, 1)",
            (code.upper(), percent, max_uses),
        )
        await db.commit()


async def create_order(
    user_id: int,
    items: list[dict[str, Any]],
    address: str,
    phone: str,
    subtotal: int,
    discount: int,
    coupon: str = "",
) -> dict[str, Any]:
    total = max(subtotal - discount, 0)
    async with connect() as db:
        cursor = await db.execute(
            """
            INSERT INTO orders (user_id, code, subtotal, discount, total, address, phone, coupon)
            VALUES (?, '', ?, ?, ?, ?, ?, ?)
            """,
            (user_id, subtotal, discount, total, address, phone, coupon),
        )
        order_id = cursor.lastrowid
        code = f"SH-{1000 + order_id}"
        await db.execute("UPDATE orders SET code = ? WHERE id = ?", (code, order_id))
        await db.executemany(
            "INSERT INTO order_items (order_id, product_id, title, price, qty) VALUES (?, ?, ?, ?, ?)",
            [
                (order_id, item["product_id"], item["title"], item["price"], item["qty"])
                for item in items
            ],
        )
        await db.commit()
    return await get_order(order_id)  # type: ignore[return-value]


async def get_order(order_id: int) -> dict[str, Any] | None:
    async with connect() as db:
        cursor = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        order = _row(await cursor.fetchone())
        if not order:
            return None
        cursor = await db.execute(
            "SELECT title, price, qty FROM order_items WHERE order_id = ?", (order_id,)
        )
        order["items"] = [dict(row) for row in await cursor.fetchall()]
        return order


async def get_order_by_authority(authority: str) -> dict[str, Any] | None:
    async with connect() as db:
        cursor = await db.execute(
            "SELECT * FROM orders WHERE authority = ?", (authority,)
        )
        return _row(await cursor.fetchone())


async def set_order_authority(order_id: int, authority: str) -> None:
    async with connect() as db:
        await db.execute(
            "UPDATE orders SET authority = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (authority, order_id),
        )
        await db.commit()


async def set_order_status(order_id: int, status: str, ref_id: str = "") -> None:
    async with connect() as db:
        await db.execute(
            """
            UPDATE orders SET status = ?, ref_id = COALESCE(NULLIF(?, ''), ref_id),
                              updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (status, ref_id, order_id),
        )
        await db.commit()


async def list_orders(status: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    query = "SELECT * FROM orders"
    params: list[Any] = []
    if status:
        query += " WHERE status = ?"
        params.append(status)
    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    async with connect() as db:
        cursor = await db.execute(query, params)
        return [dict(row) for row in await cursor.fetchall()]


async def user_orders(user_id: int, limit: int = 10) -> list[dict[str, Any]]:
    async with connect() as db:
        cursor = await db.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        )
        return [dict(row) for row in await cursor.fetchall()]


async def stats() -> dict[str, Any]:
    async with connect() as db:
        async def scalar(query: str, params: tuple = ()) -> Any:
            cursor = await db.execute(query, params)
            row = await cursor.fetchone()
            return row[0] if row else 0

        return {
            "orders_total": await scalar("SELECT COUNT(*) FROM orders"),
            "orders_today": await scalar(
                "SELECT COUNT(*) FROM orders WHERE date(created_at) = date('now')"
            ),
            "revenue": await scalar(
                "SELECT COALESCE(SUM(total), 0) FROM orders WHERE status IN ('paid','processing','shipped','delivered')"
            ),
            "users": await scalar("SELECT COUNT(*) FROM users"),
            "products": await scalar("SELECT COUNT(*) FROM products WHERE is_active = 1"),
            "pending": await scalar("SELECT COUNT(*) FROM orders WHERE status = 'pending'"),
        }
