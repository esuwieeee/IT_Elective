"""Philippine Peso display helpers."""

from __future__ import annotations

CURRENCY_CODE = "PHP"
CURRENCY_SYMBOL = "₱"


def format_php(amount: float | int | str) -> str:
    """Format a number as Philippine pesos, e.g. ₱1,299.00."""
    try:
        value = float(amount)
    except (TypeError, ValueError):
        value = 0.0
    return f"{CURRENCY_SYMBOL}{value:,.2f}"


def parse_money(value: str) -> float | None:
    cleaned = (
        value.strip()
        .replace(CURRENCY_SYMBOL, "")
        .replace("PHP", "")
        .replace("php", "")
        .replace("$", "")
        .replace(",", "")
    )
    try:
        price = float(cleaned)
    except ValueError:
        return None
    if price < 0:
        return None
    return price
