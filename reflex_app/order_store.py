"""Persist completed checkout orders (local JSON) and admin order logs."""

from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from reflex_app.currency import format_php

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ORDERS_FILE = DATA_DIR / "orders.json"


def _read() -> list[dict[str, Any]]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not ORDERS_FILE.exists():
        return []
    try:
        return json.loads(ORDERS_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def _write(orders: list[dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ORDERS_FILE.write_text(json.dumps(orders, indent=2), encoding="utf-8")


def create_order(
    *,
    user_email: str,
    lines: list[dict[str, Any]],
    total: float,
) -> dict[str, Any]:
    order = {
        "id": str(uuid.uuid4()),
        "user_email": user_email,
        "lines": lines,
        "total": round(float(total), 2),
        "created_at": int(time.time()),
    }
    orders = _read()
    orders.insert(0, order)
    _write(orders)
    return order


def get_order(order_id: str) -> dict[str, Any] | None:
    for order in _read():
        if str(order.get("id") or "") == order_id:
            return order
    return None


def _order_when_label(created: int) -> str:
    if not created:
        return "—"
    # Storefront is PH-peso priced; stamp receipts in Asia/Manila (UTC+8).
    # Use an explicit PHT label — ZoneInfo's %Z for Asia/Manila is often "PST".
    try:
        from zoneinfo import ZoneInfo

        local = datetime.fromtimestamp(created, tz=timezone.utc).astimezone(
            ZoneInfo("Asia/Manila")
        )
        return local.strftime("%Y-%m-%d %H:%M:%S") + " PHT"
    except Exception:  # noqa: BLE001
        return (
            datetime.fromtimestamp(created, tz=timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            + " UTC"
        )


def _format_order(order: dict[str, Any]) -> dict[str, Any]:
    lines = order.get("lines") or []
    summary_parts: list[str] = []
    item_count = 0
    receipt_lines: list[dict[str, Any]] = []
    for line in lines:
        qty = int(line.get("quantity") or 0)
        price = float(line.get("price") or 0)
        line_total = float(line.get("line_total") or round(price * qty, 2))
        item_count += qty
        name = str(line.get("name") or "Item")
        summary_parts.append(f"{qty}× {name}")
        receipt_lines.append(
            {
                "name": name,
                "quantity": qty,
                "price": price,
                "price_label": format_php(price),
                "line_total": line_total,
                "line_total_label": format_php(line_total),
            }
        )
    created = int(order.get("created_at") or 0)
    when = _order_when_label(created)
    total = float(order.get("total") or 0)
    order_id = str(order.get("id") or "")
    return {
        "id": order_id,
        "short_id": order_id[:8],
        "user_email": str(order.get("user_email") or ""),
        "total": total,
        "total_label": format_php(total),
        "created_at": created,
        "created_label": when,
        "item_count": item_count,
        "summary": ", ".join(summary_parts) if summary_parts else "—",
        "lines": lines,
        "receipt_lines": receipt_lines,
    }


def build_receipt(order: dict[str, Any]) -> dict[str, Any]:
    """Build a saveable plain-text receipt + structured fields for the UI."""
    formatted = _format_order(order)
    width = 52
    rule = "─" * width
    lines_out: list[str] = [
        "OPUS & PEARL",
        "Musical Instrument Store",
        "STORE RECEIPT",
        rule,
        f"Order     {formatted['id']}",
        f"Reference {formatted['short_id']}",
        f"Date      {formatted['created_label']}",
        f"Customer  {formatted['user_email'] or '—'}",
        rule,
        f"{'Item':<24}{'Qty':>5}{'Each':>11}{'Total':>12}",
        rule,
    ]
    for line in formatted["receipt_lines"]:
        name = str(line["name"])
        if len(name) > 24:
            name = name[:21] + "…"
        lines_out.append(
            f"{name:<24}{int(line['quantity']):>5}"
            f"{format_php(line['price']):>11}{format_php(line['line_total']):>12}"
        )
    lines_out.extend(
        [
            rule,
            f"{'TOTAL':<28}{formatted['total_label']:>24}",
            f"{'UNITS':<28}{str(formatted['item_count']):>24}",
            rule,
            "Thank you for your purchase.",
            "Keep this receipt for your records.",
            "",
        ]
    )
    text = "\n".join(lines_out)
    filename = f"opus-pearl-receipt-{formatted['short_id'] or 'order'}.jpg"
    return {
        **formatted,
        "receipt_text": text,
        "receipt_filename": filename,
    }


def list_orders(*, limit: int = 50) -> list[dict[str, Any]]:
    orders = _read()
    formatted = [_format_order(order) for order in orders]
    return formatted[: max(0, limit)]


def summarize_orders() -> dict[str, Any]:
    """Aggregate checkout totals for the Admin orders desk."""
    orders = _read()
    revenue = 0.0
    units = 0
    for order in orders:
        revenue += float(order.get("total") or 0)
        for line in order.get("lines") or []:
            units += int(line.get("quantity") or 0)
    revenue = round(revenue, 2)
    return {
        "order_count": len(orders),
        "units_sold": units,
        "revenue": revenue,
        "revenue_label": format_php(revenue),
    }


def orders_fingerprint() -> str:
    """Cheap change detector for live Admin sync (no full payload compare)."""
    if not ORDERS_FILE.exists():
        return "empty"
    stat = ORDERS_FILE.stat()
    return f"{stat.st_mtime_ns}:{stat.st_size}"
