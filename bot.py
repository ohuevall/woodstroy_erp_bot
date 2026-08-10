from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode

from config import Settings
from handlers.base import router as base_router
from handlers.company_expenses import router as company_expenses_router
from handlers.errors import router as errors_router
from handlers.objects import router as objects_router
from handlers.reports import router as reports_router
from handlers.settings import router as settings_router
from handlers.start import router as start_router
from services.finance_service import FinanceService
from services.sheets_client import SheetsClient
from utils.logging_config import setup_logging

LOGGER = logging.getLogger(__name__)


async def main() -> None:
    setup_logging()
    settings = Settings.from_env()

    session = AiohttpSession(proxy=settings.telegram_proxy_url)
    if settings.telegram_proxy_url:
        LOGGER.info("Telegram proxy is enabled")
    if settings.telegram_proxy_url and settings.telegram_insecure_ssl:
        session._connector_init["ssl"] = False
        LOGGER.warning("Telegram SSL verification is disabled for proxy requests")

    bot = Bot(
        token=settings.bot_token,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher()

    sheets_client = SheetsClient(settings)
    finance_service = FinanceService(sheets_client)
    await finance_service.ensure_initialized()

    dispatcher["finance_service"] = finance_service

    dispatcher.include_router(errors_router)
    dispatcher.include_router(start_router)
    dispatcher.include_router(base_router)
    dispatcher.include_router(objects_router)
    dispatcher.include_router(company_expenses_router)
    dispatcher.include_router(reports_router)
    dispatcher.include_router(settings_router)

    LOGGER.info("Bot is starting")
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        LOGGER.info("Bot stopped")
