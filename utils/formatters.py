from __future__ import annotations

from decimal import Decimal


def format_money(amount: Decimal) -> str:
    integer = int(amount)
    frac = int((amount - Decimal(integer)).copy_abs() * 100)

    grouped = f"{abs(integer):,}".replace(",", " ")
    sign = "-" if amount < 0 else ""

    if frac:
        return f"{sign}{grouped},{frac:02d} ₽"
    return f"{sign}{grouped} ₽"


def display_user(username: str | None, full_name: str) -> str:
    if username:
        return f"@{username}"
    return full_name
