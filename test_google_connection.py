from __future__ import annotations

import logging

from dotenv import load_dotenv

from services.google_sheets import GoogleSheetsService


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    load_dotenv()

    service = GoogleSheetsService()
    result = service.healthcheck()

    print("Google Sheets connected")
    print(f"Spreadsheet: {result['spreadsheet']}")


if __name__ == "__main__":
    main()
