"""اجرای پنل وب و کال‌بک پرداخت."""

import uvicorn

from app.config import settings
from app.web.main import app

if __name__ == "__main__":
    uvicorn.run(app, host=settings.web_host, port=settings.web_port)
