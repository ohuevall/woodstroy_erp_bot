from __future__ import annotations

from typing import Final

OBJECTS_SHEET: Final[str] = "objects"
COMPANY_EXPENSES_SHEET: Final[str] = "company_expenses"
DASHBOARD_SHEET: Final[str] = "dashboard"
BASE_SALES_SHEET: Final[str] = "base_sales"

OBJECTS_HEADERS: Final[list[str]] = [
    "id",
    "name",
    "client",
    "address",
    "contract_sum",
    "status",
    "created_at",
]

COMPANY_EXPENSE_HEADERS: Final[list[str]] = ["date", "category", "amount", "comment", "user"]

BASE_SALES_HEADERS: Final[list[str]] = [
    "date",
    "customer",
    "board_type",
    "quantity",
    "unit_price",
    "amount",
    "comment",
    "user",
]

OBJECT_FINANCE_HEADERS: Final[list[str]] = ["date", "type", "category", "amount", "comment", "user"]

DASHBOARD_HEADERS: Final[list[str]] = ["metric", "value"]
DASHBOARD_METRICS: Final[list[str]] = [
    "total_income",
    "total_expense",
    "profit",
    "base_income",
    "objects_count",
    "active_objects_count",
]

PRESET_CATEGORIES: Final[list[str]] = [
    "Материалы",
    "Бензин",
    "Рабочие",
    "Доставка",
    "Инструменты",
    "Реклама",
    "Прочее",
]

OBJECT_STATUSES: Final[list[str]] = ["Активный", "Пауза", "Завершен"]
