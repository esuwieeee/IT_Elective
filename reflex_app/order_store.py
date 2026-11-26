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


def _format_order(order: dict[str, Any]) -> dict[str, Any]:
    lines = order.get("lines") or []
    summary_parts: list[str] = []
    item_count = 0
    for line in lines:
        qty = int(line.get("quantity") or 0)
        item_count += qty
        summary_parts.append(f"{qty}× {line.get('name', 'Item')}")
    created = int(order.get("created_at") or 0)
    when = (
        datetime.fromtimestamp(created, tz=timezone.utc)
        .astimezone()
        .strftime("%Y-%m-%d %H:%M:%S")
        if created
        else "—"
    )
    total = float(order.get("total") or 0)
    return {
        "id": str(order.get("id") or ""),
        "short_id": str(order.get("id") or "")[:8],
        "user_email": str(order.get("user_email") or ""),
        "total": total,
        "total_label": format_php(total),
        "created_at": created,
        "created_label": when,
        "item_count": item_count,
        "summary": ", ".join(summary_parts) if summary_parts else "—",
        "lines": lines,
    }


def list_orders(*, limit: int = 50) -> list[dict[str, Any]]:
    orders = _read()
    formatted = [_format_order(order) for order in orders]
    return formatted[: max(0, limit)]


def orders_fingerprint() -> str:
    """Cheap change detector for live Admin sync (no full payload compare)."""
    if not ORDERS_FILE.exists():
        return "empty"
    stat = ORDERS_FILE.stat()
    return f"{stat.st_mtime_ns}:{stat.st_size}"
