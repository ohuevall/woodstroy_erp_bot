from __future__ import annotations

import logging
import re
from datetime import datetime
from decimal import Decimal

from services.models import BaseSalesSummary, CompanyBalance, ObjectFinanceSummary, ObjectRecord
from services.sheets_client import SheetsClient
from sheets.schema import (
    BASE_SALES_HEADERS,
    BASE_SALES_SHEET,
    COMPANY_EXPENSES_SHEET,
    COMPANY_EXPENSE_HEADERS,
    OBJECT_FINANCE_HEADERS,
    OBJECTS_HEADERS,
    OBJECTS_SHEET,
)

LOGGER = logging.getLogger(__name__)


class FinanceService:
    def __init__(self, sheets_client: SheetsClient) -> None:
        self._sheets = sheets_client

    async def ensure_initialized(self) -> None:
        await self._sheets.connect()
        await self._sheets.ensure_base_sheets()
        LOGGER.info("Finance service initialized")

    async def ensure_object_sheets(self) -> None:
        objects = await self.list_objects()
        for object_record in objects:
            await self._sheets.create_object_sheet(self.object_sheet_title(object_record))

    async def list_objects(self) -> list[ObjectRecord]:
        records = await self._sheets.list_records(OBJECTS_SHEET, OBJECTS_HEADERS)
        return [self._object_from_row(row) for row in records]

    async def get_object(self, object_id: str) -> ObjectRecord | None:
        objects = await self.list_objects()
        for object_record in objects:
            if object_record.object_id == object_id:
                return object_record
        return None

    async def create_object(
        self,
        name: str,
        client: str,
        address: str,
        contract_sum: Decimal,
        status: str,
    ) -> ObjectRecord:
        object_id = await self._next_object_id()
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        object_record = ObjectRecord(
            object_id=object_id,
            name=name,
            client=client,
            address=address,
            contract_sum=contract_sum,
            status=status,
            created_at=created_at,
        )

        await self._sheets.append_row(
            OBJECTS_SHEET,
            [
                object_record.object_id,
                object_record.name,
                object_record.client,
                object_record.address,
                str(object_record.contract_sum),
                object_record.status,
                object_record.created_at,
            ],
        )

        await self._sheets.create_object_sheet(self.object_sheet_title(object_record))
        await self._safe_update_dashboard()

        LOGGER.info("Object created: %s %s", object_record.object_id, object_record.name)
        return object_record

    async def add_company_expense(
        self,
        category: str,
        amount: Decimal,
        comment: str,
        user: str,
    ) -> None:
        row = [
            datetime.now().strftime("%Y-%m-%d"),
            category,
            str(amount),
            comment,
            user,
        ]
        await self._sheets.append_row(COMPANY_EXPENSES_SHEET, row)
        await self._safe_update_dashboard()

    async def add_base_sale(
        self,
        customer: str,
        board_type: str,
        quantity: Decimal,
        unit_price: Decimal,
        comment: str,
        user: str,
    ) -> None:
        amount = quantity * unit_price
        row = [
            datetime.now().strftime("%Y-%m-%d"),
            customer,
            board_type,
            str(quantity),
            str(unit_price),
            str(amount),
            comment,
            user,
        ]
        await self._sheets.append_row(BASE_SALES_SHEET, row)
        await self._safe_update_dashboard()
        LOGGER.info("Base sale added: customer=%s amount=%s", customer, amount)

    async def add_object_expense(
        self,
        object_id: str,
        category: str,
        amount: Decimal,
        comment: str,
        user: str,
    ) -> None:
        await self._add_object_transaction(object_id, "expense", category, amount, comment, user)

    async def add_object_income(
        self,
        object_id: str,
        amount: Decimal,
        comment: str,
        user: str,
    ) -> None:
        await self._add_object_transaction(object_id, "income", "Доход", amount, comment, user)

    async def get_object_finance(self, object_id: str) -> ObjectFinanceSummary:
        object_record = await self.get_object(object_id)
        if object_record is None:
            raise ValueError("Объект не найден")

        await self._sheets.create_object_sheet(self.object_sheet_title(object_record))
        transactions = await self._sheets.list_records(
            self.object_sheet_title(object_record),
            OBJECT_FINANCE_HEADERS,
        )

        total_income = Decimal("0")
        total_expense = Decimal("0")

        for row in transactions:
            tx_type = row.get("type", "").strip().lower()
            amount = _to_decimal(row.get("amount", "0"))
            if tx_type == "income":
                total_income += amount
            elif tx_type == "expense":
                total_expense += amount

        return ObjectFinanceSummary(
            object_record=object_record,
            total_income=total_income,
            total_expense=total_expense,
        )

    async def get_company_balance(self) -> CompanyBalance:
        objects = await self.list_objects()

        total_object_income = Decimal("0")
        total_object_expense = Decimal("0")

        for object_record in objects:
            summary = await self.get_object_finance(object_record.object_id)
            total_object_income += summary.total_income
            total_object_expense += summary.total_expense

        base_summary = await self.get_base_sales_summary()
        company_expenses_rows = await self._sheets.list_records(COMPANY_EXPENSES_SHEET, COMPANY_EXPENSE_HEADERS)
        total_company_expense = sum((_to_decimal(row.get("amount", "0")) for row in company_expenses_rows), Decimal("0"))

        return CompanyBalance(
            total_income=total_object_income + base_summary.total_income,
            total_object_expense=total_object_expense,
            total_company_expense=total_company_expense,
            total_base_income=base_summary.total_income,
        )

    async def get_base_sales_summary(self) -> BaseSalesSummary:
        rows = await self._sheets.list_records(BASE_SALES_SHEET, BASE_SALES_HEADERS)
        total_income = Decimal("0")
        total_quantity = Decimal("0")

        for row in rows:
            total_income += _to_decimal(row.get("amount", "0"))
            total_quantity += _to_decimal(row.get("quantity", "0"))

        return BaseSalesSummary(
            total_income=total_income,
            total_quantity=total_quantity,
            sales_count=len(rows),
        )

    async def update_dashboard(self) -> None:
        objects = await self.list_objects()
        balance = await self.get_company_balance()

        active_objects = sum(1 for item in objects if item.status.strip().lower() == "активный")
        metrics = {
            "total_income": str(balance.total_income),
            "total_expense": str(balance.total_expense),
            "profit": str(balance.net_profit),
            "base_income": str(balance.total_base_income),
            "objects_count": len(objects),
            "active_objects_count": active_objects,
        }
        await self._sheets.set_dashboard(metrics)

    async def _add_object_transaction(
        self,
        object_id: str,
        tx_type: str,
        category: str,
        amount: Decimal,
        comment: str,
        user: str,
    ) -> None:
        object_record = await self.get_object(object_id)
        if object_record is None:
            raise ValueError("Объект не найден")

        row = [
            datetime.now().strftime("%Y-%m-%d"),
            tx_type,
            category,
            str(amount),
            comment,
            user,
        ]

        await self._sheets.create_object_sheet(self.object_sheet_title(object_record))
        await self._sheets.append_row(self.object_sheet_title(object_record), row)
        await self._safe_update_dashboard()

    async def _safe_update_dashboard(self) -> None:
        try:
            await self.update_dashboard()
        except Exception:
            LOGGER.exception("Dashboard update failed")

    async def _next_object_id(self) -> str:
        objects = await self.list_objects()
        max_id = 0
        for object_record in objects:
            numeric = "".join(ch for ch in object_record.object_id if ch.isdigit())
            if numeric:
                max_id = max(max_id, int(numeric))
        return f"{max_id + 1:03d}"

    @staticmethod
    def object_sheet_title(object_record: ObjectRecord) -> str:
        base_name = _sanitize_sheet_name(object_record.name)
        prefix = f"OBJ_{object_record.object_id}_"
        max_len = 99
        allowed_name_len = max_len - len(prefix)
        if len(base_name) > allowed_name_len:
            base_name = base_name[:allowed_name_len]
        return f"{prefix}{base_name or 'Object'}"

    @staticmethod
    def _object_from_row(row: dict[str, str]) -> ObjectRecord:
        return ObjectRecord(
            object_id=row.get("id", ""),
            name=row.get("name", ""),
            client=row.get("client", ""),
            address=row.get("address", ""),
            contract_sum=_to_decimal(row.get("contract_sum", "0")),
            status=row.get("status", ""),
            created_at=row.get("created_at", ""),
        )


def _sanitize_sheet_name(name: str) -> str:
    cleaned = re.sub(r"[\\/\?\*\[\]:]", "_", name.strip())
    cleaned = re.sub(r"\s+", "_", cleaned)
    cleaned = re.sub(r"_+", "_", cleaned)
    return cleaned.strip("_")


def _to_decimal(value: str) -> Decimal:
    normalized = str(value).replace(" ", "").replace(",", ".")
    if not normalized:
        return Decimal("0")
    try:
        return Decimal(normalized)
    except Exception:
        return Decimal("0")
