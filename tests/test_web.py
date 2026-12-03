from fastapi.testclient import TestClient

from app.config import settings
from app.web.main import app


def make_client(temp_db):
    return TestClient(app)


def test_login_required(temp_db):
    with make_client(temp_db) as client:
        response = client.get("/", follow_redirects=False)
        assert response.status_code == 307
        assert response.headers["location"] == "/login"


def test_login_and_dashboard(temp_db):
    object.__setattr__(settings, "admin_password", "secret-pass")
    with make_client(temp_db) as client:
        bad = client.post("/login", data={"username": settings.admin_username, "password": "wrong"})
        assert "اشتباه" in bad.text

        ok = client.post(
            "/login",
            data={"username": settings.admin_username, "password": "secret-pass"},
            follow_redirects=False,
        )
        assert ok.status_code == 303

        dashboard = client.get("/")
        assert dashboard.status_code == 200
        assert "داشبورد" in dashboard.text

        products = client.get("/products")
        assert "قهوه" in products.text


def test_create_product_and_order_page(temp_db):
    object.__setattr__(settings, "admin_password", "secret-pass")
    with make_client(temp_db) as client:
        client.post(
            "/login",
            data={"username": settings.admin_username, "password": "secret-pass"},
        )
        client.post(
            "/products/new",
            data={"title": "محصول تستی", "price": "123000", "stock": "3", "description": "دمو"},
        )
        listing = client.get("/products")
        assert "محصول تستی" in listing.text

        coupons = client.get("/coupons")
        assert "WELCOME10" in coupons.text

        callback = client.get("/payment/callback?Authority=UNKNOWN&Status=OK")
        assert "یافت نشد" in callback.text


def test_healthz(temp_db):
    with make_client(temp_db) as client:
        assert client.get("/healthz").json() == {"status": "ok"}
