"""اجرای ربات تلگرام."""

import asyncio
import logging

from app.bot.main import run

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        asyncio.run(run())
    except (KeyboardInterrupt, SystemExit) as exc:
        logging.getLogger(__name__).info("خروج: %s", exc)
