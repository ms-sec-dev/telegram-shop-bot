import pytest

from app.payments import Zarinpal


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    async def json(self, content_type=None):
        return self._payload

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


class FakeSession:
    payload = {}

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def post(self, url, json=None, timeout=None):
        FakeSession.last = {"url": url, "json": json}
        return FakeResponse(FakeSession.payload)


@pytest.mark.asyncio
async def test_request_success(monkeypatch):
    import app.payments as payments

    FakeSession.payload = {"data": {"code": 100, "authority": "A000000000000000000000000000001"}, "errors": []}
    monkeypatch.setattr(payments.aiohttp, "ClientSession", FakeSession)

    gateway = Zarinpal("merchant-id", sandbox=True)
    result = await gateway.request(150_000, "سفارش تست", "https://example.com/callback", "09120000000")

    assert result.ok
    assert result.authority.startswith("A000")
    assert "StartPay" in result.url
    assert FakeSession.last["json"]["amount"] == 1_500_000
    assert FakeSession.last["url"].startswith("https://sandbox.zarinpal.com")


@pytest.mark.asyncio
async def test_request_error(monkeypatch):
    import app.payments as payments

    FakeSession.payload = {"data": {}, "errors": {"code": -9, "message": "validation error"}}
    monkeypatch.setattr(payments.aiohttp, "ClientSession", FakeSession)

    result = await Zarinpal("merchant-id").request(1000, "x", "https://example.com/cb")
    assert not result.ok
    assert "validation" in result.message


@pytest.mark.asyncio
async def test_verify_success(monkeypatch):
    import app.payments as payments

    FakeSession.payload = {"data": {"code": 101, "ref_id": 987654}, "errors": []}
    monkeypatch.setattr(payments.aiohttp, "ClientSession", FakeSession)

    result = await Zarinpal("merchant-id").verify(50_000, "A0001")
    assert result.ok
    assert result.ref_id == "987654"
