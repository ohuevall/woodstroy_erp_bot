from __future__ import annotations

import asyncio

from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from dotenv import dotenv_values


async def main() -> None:
    config = dotenv_values(".env")
    token = config.get("BOT_TOKEN")
    if not token:
        raise RuntimeError("BOT_TOKEN is missing in .env")

    proxy_url = config.get("TELEGRAM_PROXY_URL") or None
    session = AiohttpSession(proxy=proxy_url)
    insecure_ssl = str(config.get("TELEGRAM_INSECURE_SSL", "")).lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    if proxy_url and insecure_ssl:
        session._connector_init["ssl"] = False

    bot = Bot(token, session=session)
    try:
        me = await bot.get_me()
        print(f"Telegram bot connected: @{me.username} ({me.id})")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
