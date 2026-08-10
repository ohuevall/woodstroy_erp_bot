from __future__ import annotations

import os
import logging
from dataclasses import dataclass

from dotenv import load_dotenv

LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class Settings:
    bot_token: str
    google_sheet_id: str
    google_service_account_file: str
    telegram_proxy_url: str | None = None
    telegram_insecure_ssl: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()

        bot_token = os.getenv("BOT_TOKEN", "").strip()
        google_sheet_id = os.getenv("GOOGLE_SHEET_ID", "").strip()
        google_service_account_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "").strip()
        telegram_proxy_url = os.getenv("TELEGRAM_PROXY_URL", "").strip() or None
        telegram_insecure_ssl = os.getenv("TELEGRAM_INSECURE_SSL", "").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }

        missing = [
            key
            for key, value in {
                "BOT_TOKEN": bot_token,
                "GOOGLE_SHEET_ID": google_sheet_id,
                "GOOGLE_SERVICE_ACCOUNT_FILE": google_service_account_file,
            }.items()
            if not value
        ]

        if missing:
            message = f"Missing required env vars: {', '.join(missing)}"
            LOGGER.error(message)
            raise ValueError(message)

        return cls(
            bot_token=bot_token,
            google_sheet_id=google_sheet_id,
            google_service_account_file=google_service_account_file,
            telegram_proxy_url=telegram_proxy_url,
            telegram_insecure_ssl=telegram_insecure_ssl,
        )
