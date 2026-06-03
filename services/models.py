from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(slots=True)
class ObjectRecord:
    object_id: str
    name: str
    client: str
    address: str
    contract_sum: Decimal
    status: str
    created_at: str


@dataclass(slots=True)
class ObjectFinanceSummary:
    object_record: ObjectRecord
    total_income: Decimal
    total_expense: Decimal

    @property
    def profit(self) -> Decimal:
        return self.total_income - self.total_expense


@dataclass(slots=True)
class CompanyBalance:
    total_income: Decimal
    total_object_expense: Decimal
    total_company_expense: Decimal
    total_base_income: Decimal = Decimal("0")

    @property
    def total_object_income(self) -> Decimal:
        return self.total_income - self.total_base_income

    @property
    def total_expense(self) -> Decimal:
        return self.total_object_expense + self.total_company_expense

    @property
    def net_profit(self) -> Decimal:
        return self.total_income - self.total_expense


@dataclass(slots=True)
class BaseSalesSummary:
    total_income: Decimal
    total_quantity: Decimal
    sales_count: int
