from __future__ import annotations

import asyncio
import logging
from typing import Any

import gspread
from google.oauth2.service_account import Credentials
from gspread.exceptions import WorksheetNotFound
from gspread.spreadsheet import Spreadsheet
from gspread.worksheet import Worksheet

from config import Settings
from sheets.schema import (
    COMPANY_EXPENSES_SHEET,
    COMPANY_EXPENSE_HEADERS,
    BASE_SALES_HEADERS,
    BASE_SALES_SHEET,
    DASHBOARD_HEADERS,
    DASHBOARD_METRICS,
    DASHBOARD_SHEET,
    OBJECT_FINANCE_HEADERS,
    OBJECTS_HEADERS,
    OBJECTS_SHEET,
)

LOGGER = logging.getLogger(__name__)


class SheetsClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._spreadsheet: Spreadsheet | None = None
        self._connect_lock = asyncio.Lock()

    async def connect(self) -> None:
        async with self._connect_lock:
            if self._spreadsheet is not None:
                return
            await asyncio.to_thread(self._connect_sync)
            LOGGER.info("Connected to Google Sheets")

    def _connect_sync(self) -> None:
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        credentials = Credentials.from_service_account_file(
            self._settings.google_service_account_file,
            scopes=scopes,
        )
        client = gspread.authorize(credentials)
        self._spreadsheet = client.open_by_key(self._settings.google_sheet_id)

    async def ensure_base_sheets(self) -> None:
        await self.ensure_sheet_with_headers(OBJECTS_SHEET, OBJECTS_HEADERS)
        await self.ensure_sheet_with_headers(COMPANY_EXPENSES_SHEET, COMPANY_EXPENSE_HEADERS)
        await self.ensure_sheet_with_headers(BASE_SALES_SHEET, BASE_SALES_HEADERS)
        await self._ensure_dashboard_sheet()

    async def ensure_sheet_with_headers(self, title: str, headers: list[str]) -> None:
        await asyncio.to_thread(self._ensure_sheet_with_headers_sync, title, headers)

    def _ensure_sheet_with_headers_sync(self, title: str, headers: list[str]) -> None:
        worksheet = self._get_or_create_worksheet_sync(title, rows=2000, cols=max(len(headers), 6))
        first_row = worksheet.row_values(1)
        if first_row != headers:
            worksheet.update("A1", [headers])

    async def create_object_sheet(self, title: str) -> None:
        await asyncio.to_thread(self._create_object_sheet_sync, title)

    def _create_object_sheet_sync(self, title: str) -> None:
        worksheet = self._get_or_create_worksheet_sync(title, rows=5000, cols=8)
        first_row = worksheet.row_values(1)
        if first_row != OBJECT_FINANCE_HEADERS:
            worksheet.update("A1", [OBJECT_FINANCE_HEADERS])

    async def append_row(self, sheet_title: str, row: list[Any]) -> None:
        await asyncio.to_thread(self._append_row_sync, sheet_title, row)

    def _append_row_sync(self, sheet_title: str, row: list[Any]) -> None:
        worksheet = self._get_worksheet_sync(sheet_title)
        worksheet.append_row(row, value_input_option="USER_ENTERED")

    async def list_records(self, sheet_title: str, headers: list[str]) -> list[dict[str, str]]:
        return await asyncio.to_thread(self._list_records_sync, sheet_title, headers)

    def _list_records_sync(self, sheet_title: str, headers: list[str]) -> list[dict[str, str]]:
        worksheet = self._get_worksheet_sync(sheet_title)
        raw_records = worksheet.get_all_records(expected_headers=headers, default_blank="")
        normalized: list[dict[str, str]] = []

        for record in raw_records:
            row: dict[str, str] = {}
            for header in headers:
                value = record.get(header, "")
                row[header] = str(value) if value is not None else ""
            normalized.append(row)

        return normalized

    async def set_dashboard(self, metrics: dict[str, Any]) -> None:
        await asyncio.to_thread(self._set_dashboard_sync, metrics)

    def _set_dashboard_sync(self, metrics: dict[str, Any]) -> None:
        worksheet = self._get_or_create_worksheet_sync(DASHBOARD_SHEET, rows=100, cols=4)

        rows: list[list[Any]] = [DASHBOARD_HEADERS]
        for metric in DASHBOARD_METRICS:
            rows.append([metric, metrics.get(metric, 0)])

        worksheet.update("A1", rows)

    async def _ensure_dashboard_sheet(self) -> None:
        await asyncio.to_thread(self._ensure_dashboard_sheet_sync)

    def _ensure_dashboard_sheet_sync(self) -> None:
        worksheet = self._get_or_create_worksheet_sync(DASHBOARD_SHEET, rows=100, cols=4)
        values = worksheet.get_all_values()
        if not values:
            rows: list[list[Any]] = [DASHBOARD_HEADERS]
            for metric in DASHBOARD_METRICS:
                rows.append([metric, "0"])
            worksheet.update("A1", rows)

    def _get_or_create_worksheet_sync(self, title: str, rows: int, cols: int) -> Worksheet:
        spreadsheet = self._require_spreadsheet()
        try:
            return spreadsheet.worksheet(title)
        except WorksheetNotFound:
            LOGGER.info("Creating worksheet %s", title)
            return spreadsheet.add_worksheet(title=title, rows=rows, cols=cols)

    def _get_worksheet_sync(self, title: str) -> Worksheet:
        spreadsheet = self._require_spreadsheet()
        return spreadsheet.worksheet(title)

    def _require_spreadsheet(self) -> Spreadsheet:
        if self._spreadsheet is None:
            raise RuntimeError("SheetsClient is not connected")
        return self._spreadsheet
