"""Persist completed checkout orders (local JSON)."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ORDERS_FILE = DATA_DIR / "orders.json"


def _read() -> list[dict[str, Any]]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not ORDERS_FILE.exists():
        return []
    return json.loads(ORDERS_FILE.read_text(encoding="utf-8"))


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
