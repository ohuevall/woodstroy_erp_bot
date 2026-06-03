from __future__ import annotations

import asyncio
import logging
import os
import re
from datetime import datetime
from decimal import Decimal
from typing import Any

import gspread
from dotenv import load_dotenv
from gspread.exceptions import APIError, SpreadsheetNotFound, WorksheetNotFound
from gspread.spreadsheet import Spreadsheet
from gspread.worksheet import Worksheet

LOGGER = logging.getLogger(__name__)

OBJECTS_SHEET = "objects"
COMPANY_EXPENSES_SHEET = "company_expenses"
DASHBOARD_SHEET = "dashboard"
BASE_SALES_SHEET = "base_sales"

OBJECTS_HEADERS = ["id", "name", "client", "address", "contract_sum", "status", "created_at"]
COMPANY_EXPENSES_HEADERS = ["date", "category", "amount", "comment", "user"]
BASE_SALES_HEADERS = [
    "date",
    "customer",
    "board_type",
    "quantity",
    "unit_price",
    "amount",
    "comment",
    "user",
]
OBJECT_FINANCE_HEADERS = ["date", "type", "category", "amount", "comment", "user"]
DASHBOARD_HEADERS = ["metric", "value"]


class GoogleSheetsService:
    def __init__(
        self,
        sheet_id: str | None = None,
        service_account_file: str | None = None,
        auto_initialize: bool = True,
    ) -> None:
        load_dotenv()
        self.sheet_id = (sheet_id or os.getenv("GOOGLE_SHEET_ID", "")).strip()
        self.service_account_file = (
            service_account_file or os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "")
        ).strip()
        self.spreadsheet: Spreadsheet | None = None

        self._validate_env()
        self._connect()

        if auto_initialize:
            self.initialize()

    def _validate_env(self) -> None:
        missing = []
        if not self.sheet_id:
            missing.append("GOOGLE_SHEET_ID")
        if not self.service_account_file:
            missing.append("GOOGLE_SERVICE_ACCOUNT_FILE")

        if missing:
            message = f"Missing required environment variables: {', '.join(missing)}"
            LOGGER.error(message)
            raise RuntimeError(message)

    def _connect(self) -> None:
        try:
            LOGGER.info("Connecting to Google Sheets")
            client = gspread.service_account(filename=self.service_account_file)
            self.spreadsheet = client.open_by_key(self.sheet_id)
            LOGGER.info("Connected to spreadsheet: %s", self.spreadsheet.title)
        except FileNotFoundError as exc:
            message = f"Не найден service-account.json: {self.service_account_file}"
            LOGGER.exception(message)
            raise FileNotFoundError(message) from exc
        except PermissionError as exc:
            message = "Нет доступа к service-account.json"
            LOGGER.exception(message)
            raise PermissionError(message) from exc
        except SpreadsheetNotFound as exc:
            message = (
                "Неверный GOOGLE_SHEET_ID или таблица не расшарена на service account"
            )
            LOGGER.exception(message)
            raise SpreadsheetNotFound(message) from exc
        except APIError as exc:
            message = self._api_error_message(exc)
            LOGGER.exception(message)
            raise RuntimeError(message) from exc
        except Exception as exc:
            LOGGER.exception("Google Sheets connection failed")
            raise RuntimeError("Не удалось подключиться к Google Sheets") from exc

    def initialize(self) -> None:
        self._ensure_sheet(OBJECTS_SHEET, OBJECTS_HEADERS)
        self._ensure_sheet(COMPANY_EXPENSES_SHEET, COMPANY_EXPENSES_HEADERS)
        self._ensure_sheet(BASE_SALES_SHEET, BASE_SALES_HEADERS)
        self._ensure_sheet(DASHBOARD_SHEET, DASHBOARD_HEADERS)
        self._update_dashboard()
        LOGGER.info("Google Sheets initialization completed")

    async def initialize_async(self) -> None:
        await asyncio.to_thread(self.initialize)

    def healthcheck(self) -> dict[str, str]:
        spreadsheet = self._require_spreadsheet()
        LOGGER.info("Google Sheets healthcheck ok: %s", spreadsheet.title)
        return {"status": "ok", "spreadsheet": spreadsheet.title}

    async def healthcheck_async(self) -> dict[str, str]:
        return await asyncio.to_thread(self.healthcheck)

    def create_object(
        self,
        name: str,
        client: str,
        address: str,
        contract_sum: int | float | Decimal | str,
        status: str,
        object_id: str | None = None,
        created_at: str | None = None,
    ) -> dict[str, str]:
        object_id = object_id or self._next_object_id()
        created_at = created_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sheet_title = self._object_sheet_title(object_id, name)

        row = [
            object_id,
            name,
            client,
            address,
            str(_to_decimal(contract_sum)),
            status,
            created_at,
        ]
        self._worksheet(OBJECTS_SHEET).append_row(row, value_input_option="USER_ENTERED")
        self._ensure_sheet(sheet_title, OBJECT_FINANCE_HEADERS, rows=5000, cols=8)
        self._update_dashboard()

        LOGGER.info("Created object %s (%s)", object_id, name)
        return {
            "id": object_id,
            "name": name,
            "client": client,
            "address": address,
            "contract_sum": str(_to_decimal(contract_sum)),
            "status": status,
            "created_at": created_at,
            "sheet": sheet_title,
        }

    async def create_object_async(self, *args: Any, **kwargs: Any) -> dict[str, str]:
        return await asyncio.to_thread(self.create_object, *args, **kwargs)

    def add_object_expense(
        self,
        object_id: str,
        category: str,
        amount: int | float | Decimal | str,
        comment: str,
        user: str,
        date: str | None = None,
    ) -> None:
        self._add_object_transaction(
            object_id=object_id,
            transaction_type="expense",
            category=category,
            amount=amount,
            comment=comment,
            user=user,
            date=date,
        )
        LOGGER.info("Added object expense: object=%s amount=%s", object_id, amount)

    async def add_object_expense_async(self, *args: Any, **kwargs: Any) -> None:
        await asyncio.to_thread(self.add_object_expense, *args, **kwargs)

    def add_object_income(
        self,
        object_id: str,
        amount: int | float | Decimal | str,
        comment: str,
        user: str,
        date: str | None = None,
    ) -> None:
        self._add_object_transaction(
            object_id=object_id,
            transaction_type="income",
            category="Доход",
            amount=amount,
            comment=comment,
            user=user,
            date=date,
        )
        LOGGER.info("Added object income: object=%s amount=%s", object_id, amount)

    async def add_object_income_async(self, *args: Any, **kwargs: Any) -> None:
        await asyncio.to_thread(self.add_object_income, *args, **kwargs)

    def add_company_expense(
        self,
        category: str,
        amount: int | float | Decimal | str,
        comment: str,
        user: str,
        date: str | None = None,
    ) -> None:
        row = [
            date or datetime.now().strftime("%Y-%m-%d"),
            category,
            str(_to_decimal(amount)),
            comment,
            user,
        ]
        self._worksheet(COMPANY_EXPENSES_SHEET).append_row(row, value_input_option="USER_ENTERED")
        self._update_dashboard()
        LOGGER.info("Added company expense: category=%s amount=%s", category, amount)

    async def add_company_expense_async(self, *args: Any, **kwargs: Any) -> None:
        await asyncio.to_thread(self.add_company_expense, *args, **kwargs)

    def get_object_finance(self, object_id: str) -> dict[str, Decimal]:
        object_row = self._find_object(object_id)
        if object_row is None:
            raise ValueError(f"Object not found: {object_id}")

        sheet_title = self._object_sheet_title(object_row["id"], object_row["name"])
        income = Decimal("0")
        expense = Decimal("0")

        for row in self._records(sheet_title, OBJECT_FINANCE_HEADERS):
            amount = _to_decimal(row.get("amount", "0"))
            transaction_type = row.get("type", "").lower()
            if transaction_type == "income":
                income += amount
            elif transaction_type == "expense":
                expense += amount

        return {"income": income, "expense": expense, "profit": income - expense}

    async def get_object_finance_async(self, object_id: str) -> dict[str, Decimal]:
        return await asyncio.to_thread(self.get_object_finance, object_id)

    def get_company_balance(self) -> dict[str, Decimal]:
        total_income = Decimal("0")
        total_object_expense = Decimal("0")

        for object_row in self._records(OBJECTS_SHEET, OBJECTS_HEADERS):
            finance = self.get_object_finance(object_row["id"])
            total_income += finance["income"]
            total_object_expense += finance["expense"]

        company_expenses = sum(
            (
                _to_decimal(row.get("amount", "0"))
                for row in self._records(COMPANY_EXPENSES_SHEET, COMPANY_EXPENSES_HEADERS)
            ),
            Decimal("0"),
        )
        total_expense = total_object_expense + company_expenses

        return {
            "total_income": total_income,
            "total_expense": total_expense,
            "profit": total_income - total_expense,
        }

    async def get_company_balance_async(self) -> dict[str, Decimal]:
        return await asyncio.to_thread(self.get_company_balance)

    def _add_object_transaction(
        self,
        object_id: str,
        transaction_type: str,
        category: str,
        amount: int | float | Decimal | str,
        comment: str,
        user: str,
        date: str | None = None,
    ) -> None:
        object_row = self._find_object(object_id)
        if object_row is None:
            raise ValueError(f"Object not found: {object_id}")

        sheet_title = self._object_sheet_title(object_row["id"], object_row["name"])
        row = [
            date or datetime.now().strftime("%Y-%m-%d"),
            transaction_type,
            category,
            str(_to_decimal(amount)),
            comment,
            user,
        ]
        self._worksheet(sheet_title).append_row(row, value_input_option="USER_ENTERED")
        self._update_dashboard()

    def _ensure_sheet(
        self,
        title: str,
        headers: list[str],
        rows: int = 1000,
        cols: int | None = None,
    ) -> Worksheet:
        spreadsheet = self._require_spreadsheet()
        try:
            worksheet = spreadsheet.worksheet(title)
        except WorksheetNotFound:
            LOGGER.info("Creating worksheet: %s", title)
            worksheet = spreadsheet.add_worksheet(
                title=title,
                rows=rows,
                cols=cols or max(len(headers), 6),
            )

        current_headers = worksheet.row_values(1)
        if current_headers != headers:
            LOGGER.info("Updating headers for worksheet: %s", title)
            worksheet.update("A1", [headers])

        return worksheet

    def _worksheet(self, title: str) -> Worksheet:
        try:
            return self._require_spreadsheet().worksheet(title)
        except WorksheetNotFound as exc:
            LOGGER.exception("Worksheet not found: %s", title)
            raise WorksheetNotFound(f"Worksheet not found: {title}") from exc

    def _records(self, title: str, headers: list[str]) -> list[dict[str, str]]:
        try:
            records = self._worksheet(title).get_all_records(
                expected_headers=headers,
                default_blank="",
            )
        except APIError as exc:
            LOGGER.exception("Failed to read worksheet: %s", title)
            raise RuntimeError(self._api_error_message(exc)) from exc

        normalized: list[dict[str, str]] = []
        for record in records:
            normalized.append({header: str(record.get(header, "")) for header in headers})
        return normalized

    def _find_object(self, object_id: str) -> dict[str, str] | None:
        for row in self._records(OBJECTS_SHEET, OBJECTS_HEADERS):
            if row["id"] == object_id:
                return row
        return None

    def _next_object_id(self) -> str:
        max_id = 0
        for row in self._records(OBJECTS_SHEET, OBJECTS_HEADERS):
            digits = "".join(ch for ch in row["id"] if ch.isdigit())
            if digits:
                max_id = max(max_id, int(digits))
        return f"{max_id + 1:03d}"

    def _update_dashboard(self) -> None:
        objects = self._records(OBJECTS_SHEET, OBJECTS_HEADERS)
        balance = self.get_company_balance_without_dashboard()
        rows = [
            DASHBOARD_HEADERS,
            ["total_income", str(balance["total_income"])],
            ["total_expense", str(balance["total_expense"])],
            ["profit", str(balance["profit"])],
            ["objects_count", str(len(objects))],
            [
                "active_objects_count",
                str(sum(1 for row in objects if row["status"].lower() == "активный")),
            ],
        ]
        self._worksheet(DASHBOARD_SHEET).update("A1", rows)

    def get_company_balance_without_dashboard(self) -> dict[str, Decimal]:
        total_income = Decimal("0")
        total_object_expense = Decimal("0")

        for object_row in self._records(OBJECTS_SHEET, OBJECTS_HEADERS):
            sheet_title = self._object_sheet_title(object_row["id"], object_row["name"])
            for row in self._records(sheet_title, OBJECT_FINANCE_HEADERS):
                amount = _to_decimal(row.get("amount", "0"))
                if row.get("type", "").lower() == "income":
                    total_income += amount
                elif row.get("type", "").lower() == "expense":
                    total_object_expense += amount

        company_expenses = sum(
            (
                _to_decimal(row.get("amount", "0"))
                for row in self._records(COMPANY_EXPENSES_SHEET, COMPANY_EXPENSES_HEADERS)
            ),
            Decimal("0"),
        )
        total_expense = total_object_expense + company_expenses
        return {
            "total_income": total_income,
            "total_expense": total_expense,
            "profit": total_income - total_expense,
        }

    def _require_spreadsheet(self) -> Spreadsheet:
        if self.spreadsheet is None:
            raise RuntimeError("Google Sheets service is not connected")
        return self.spreadsheet

    @staticmethod
    def _object_sheet_title(object_id: str, name: str) -> str:
        cleaned_name = re.sub(r"[\\/?*\\[\\]:]", "_", name.strip())
        cleaned_name = re.sub(r"\s+", "_", cleaned_name)
        cleaned_name = re.sub(r"_+", "_", cleaned_name).strip("_") or "Object"
        prefix = f"OBJ_{object_id}_"
        return f"{prefix}{cleaned_name[: 99 - len(prefix)]}"

    @staticmethod
    def _api_error_message(exc: APIError) -> str:
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        if status_code == 403:
            return "Нет доступа к таблице. Проверьте, что таблица расшарена на service account"
        if status_code == 404:
            return "Неверный GOOGLE_SHEET_ID"
        return "Ошибка Google Sheets API"


def _to_decimal(value: int | float | Decimal | str) -> Decimal:
    normalized = str(value).replace(" ", "").replace(",", ".")
    if not normalized:
        return Decimal("0")
    return Decimal(normalized)
