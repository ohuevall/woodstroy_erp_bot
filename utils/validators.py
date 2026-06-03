from __future__ import annotations

from decimal import Decimal, InvalidOperation


def parse_amount(value: str) -> Decimal:
    normalized = value.strip().replace(" ", "").replace(",", ".")
    if not normalized:
        raise ValueError("Сумма не может быть пустой")

    try:
        amount = Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError("Введите корректную сумму") from exc

    if amount <= Decimal("0"):
        raise ValueError("Сумма должна быть больше нуля")

    return amount.quantize(Decimal("0.01"))
