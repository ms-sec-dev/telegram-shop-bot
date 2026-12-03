"""احراز هویت ساده ادمین با کوکی امضاشده."""

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.config import settings

COOKIE_NAME = "shop_admin"
MAX_AGE = 60 * 60 * 12

_serializer = URLSafeTimedSerializer(settings.secret_key, salt="shop-admin")


def create_token(username: str) -> str:
    return _serializer.dumps({"user": username})


def read_token(token: str | None) -> str | None:
    if not token:
        return None
    try:
        data = _serializer.loads(token, max_age=MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None
    return data.get("user")
