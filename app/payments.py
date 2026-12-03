"""کلاینت درگاه پرداخت زرین‌پال (API نسخه ۴)."""

import logging
from dataclasses import dataclass

import aiohttp

log = logging.getLogger(__name__)


@dataclass
class PaymentResult:
    ok: bool
    authority: str = ""
    url: str = ""
    ref_id: str = ""
    message: str = ""


class Zarinpal:
    def __init__(self, merchant_id: str, sandbox: bool = True) -> None:
        self.merchant_id = merchant_id
        self.base = (
            "https://sandbox.zarinpal.com" if sandbox else "https://payment.zarinpal.com"
        )

    async def request(
        self, amount_toman: int, description: str, callback_url: str, mobile: str = ""
    ) -> PaymentResult:
        payload = {
            "merchant_id": self.merchant_id,
            "amount": amount_toman * 10,
            "callback_url": callback_url,
            "description": description,
            "metadata": {"mobile": mobile} if mobile else {},
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base}/pg/v4/payment/request.json", json=payload, timeout=20
                ) as response:
                    data = await response.json(content_type=None)
        except Exception as exc:  # noqa: BLE001
            log.warning("zarinpal request failed: %s", exc)
            return PaymentResult(ok=False, message="خطا در ارتباط با درگاه پرداخت")

        body = data.get("data") or {}
        if data.get("errors") or body.get("code") not in (100, 101):
            message = (data.get("errors") or {}).get("message", "درخواست پرداخت ناموفق بود")
            return PaymentResult(ok=False, message=str(message))

        authority = body.get("authority", "")
        return PaymentResult(
            ok=True,
            authority=authority,
            url=f"{self.base}/pg/StartPay/{authority}",
        )

    async def verify(self, amount_toman: int, authority: str) -> PaymentResult:
        payload = {
            "merchant_id": self.merchant_id,
            "amount": amount_toman * 10,
            "authority": authority,
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base}/pg/v4/payment/verify.json", json=payload, timeout=20
                ) as response:
                    data = await response.json(content_type=None)
        except Exception as exc:  # noqa: BLE001
            log.warning("zarinpal verify failed: %s", exc)
            return PaymentResult(ok=False, message="خطا در تایید پرداخت")

        body = data.get("data") or {}
        if body.get("code") in (100, 101):
            return PaymentResult(ok=True, ref_id=str(body.get("ref_id", "")))
        message = (data.get("errors") or {}).get("message", "پرداخت تایید نشد")
        return PaymentResult(ok=False, message=str(message))
