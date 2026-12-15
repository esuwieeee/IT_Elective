"""Pure analytics helpers for Admin live charts (no Reflex State)."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from reflex_app.inventory_store import effective_stock_tag

# Distinct palette for department bars / pie slices (cycles if more series).
_DEPT_COLORS = (
    "#b45309",  # amber
    "#0f766e",  # teal
    "#7c3aed",  # violet
    "#be123c",  # rose
    "#0369a1",  # sky
    "#4d7c0f",  # lime
    "#c2410c",  # orange
    "#334155",  # slate
)

_STOCK_STATUS_COLORS = {
    "In Stock": "#0f766e",
    "Low Stock": "#d97706",
    "Overstock": "#7c3aed",
    "Out of Stock": "#be123c",
    "No stock": "#94a3b8",
}


def _dept_fill(index: int) -> str:
    return _DEPT_COLORS[index % len(_DEPT_COLORS)]


def _manila_day_label(created_at: int) -> str:
    if not created_at:
        return "—"
    try:
        from zoneinfo import ZoneInfo

        local = datetime.fromtimestamp(created_at, tz=timezone.utc).astimezone(
            ZoneInfo("Asia/Manila")
        )
        return local.strftime("%m-%d")
    except Exception:  # noqa: BLE001
        return datetime.fromtimestamp(created_at, tz=timezone.utc).strftime("%m-%d")


def _short_dept(dept: str) -> str:
    short = (dept or "Other").split(",")[0].strip() or "Other"
    if len(short) > 18:
        return short[:16] + "…"
    return short


def revenue_by_day(orders: list[dict[str, Any]], *, limit_days: int = 14) -> list[dict[str, Any]]:
    """Daily revenue series for line charts (newest day last)."""
    buckets: dict[str, float] = defaultdict(float)
    order_keys: list[tuple[int, str]] = []
    seen: set[str] = set()
    for order in orders:
        created = int(order.get("created_at") or 0)
        day = _manila_day_label(created)
        buckets[day] += float(order.get("total") or 0)
        if day not in seen:
            order_keys.append((created, day))
            seen.add(day)
    # Chronological by first-seen created_at (orders are newest-first).
    chronological = sorted(order_keys, key=lambda pair: pair[0])
    days = [day for _, day in chronological]
    if limit_days > 0:
        days = days[-limit_days:]
    return [
        {"day": day, "revenue": round(float(buckets[day]), 2)}
        for day in days
    ]


def units_by_department(
    orders: list[dict[str, Any]],
    inventory_items: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Units sold grouped by department (order lines + inventory category)."""
    id_to_dept: dict[str, str] = {}
    for item in inventory_items or []:
        id_to_dept[str(item.get("id") or "")] = str(item.get("category") or "Other")

    totals: dict[str, int] = defaultdict(int)
    for order in orders:
        for line in order.get("lines") or []:
            item_id = str(line.get("item_id") or "")
            dept = id_to_dept.get(item_id) or str(line.get("category") or "Other")
            totals[_short_dept(dept)] += int(line.get("quantity") or 0)

    ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)[:8]
    return [
        {"department": name, "units": qty, "fill": _dept_fill(index)}
        for index, (name, qty) in enumerate(ranked)
    ]


def stock_status_breakdown(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Active inventory counts by effective stock tag."""
    counts: dict[str, int] = defaultdict(int)
    labels = {
        "normal": "In Stock",
        "low_stock": "Low Stock",
        "overstock": "Overstock",
        "out_of_stock": "Out of Stock",
    }
    for item in items:
        if item.get("archived"):
            continue
        tag = effective_stock_tag(item)
        counts[labels.get(tag, tag)] += 1
    order = ["In Stock", "Low Stock", "Overstock", "Out of Stock"]
    rows = [
        {
            "status": label,
            "count": int(counts.get(label, 0)),
            "fill": _STOCK_STATUS_COLORS.get(label, _dept_fill(i)),
        }
        for i, label in enumerate(order)
        if counts.get(label, 0) > 0
    ]
    return rows or [
        {
            "status": "No stock",
            "count": 0,
            "fill": _STOCK_STATUS_COLORS["No stock"],
        }
    ]


def stock_by_department(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sum of stock_quantity for active items, by department."""
    totals: dict[str, int] = defaultdict(int)
    for item in items:
        if item.get("archived"):
            continue
        totals[_short_dept(str(item.get("category") or "Other"))] += int(
            item.get("stock_quantity") or 0
        )
    ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)[:8]
    return [
        {"department": name, "stock": qty, "fill": _dept_fill(index)}
        for index, (name, qty) in enumerate(ranked)
    ]
