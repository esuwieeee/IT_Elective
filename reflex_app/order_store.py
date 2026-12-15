"""Checkout orders: local JSON + optional Supabase (deploy-ready)."""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from reflex_app.currency import format_php
from reflex_app.supabase_client import credentials_configured, get_supabase
from reflex_app import sync_bus

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ORDERS_FILE = DATA_DIR / "orders.json"

_REMOTE_TIMEOUT_S = 4.0
_SUPABASE_COOLDOWN_S = 60.0

_orders_cache: list[dict[str, Any]] | None = None
_orders_mtime_ns: int | None = None
_orders_fp_cache: str = "empty"
_supabase_down_until: float = 0.0
_migrated_to_supabase: bool = False
_manila_tz = None


def _get_manila_tz():
    global _manila_tz
    if _manila_tz is not None:
        return _manila_tz
    try:
        from zoneinfo import ZoneInfo

        _manila_tz = ZoneInfo("Asia/Manila")
    except Exception:  # noqa: BLE001
        _manila_tz = False
    return _manila_tz


def _supabase_cooling_down() -> bool:
    return time.time() < _supabase_down_until


def _mark_supabase_down(_error: BaseException | None = None) -> None:
    global _supabase_down_until
    _supabase_down_until = time.time() + _SUPABASE_COOLDOWN_S


def _mark_supabase_up() -> None:
    global _supabase_down_until
    _supabase_down_until = 0.0


def _normalize_order(raw: dict[str, Any]) -> dict[str, Any]:
    lines = raw.get("lines") or []
    if not isinstance(lines, list):
        lines = []
    return {
        "id": str(raw.get("id") or ""),
        "user_email": str(raw.get("user_email") or ""),
        "lines": lines,
        "total": round(float(raw.get("total") or 0), 2),
        "created_at": int(raw.get("created_at") or 0),
    }


def _read_local() -> list[dict[str, Any]]:
    global _orders_cache, _orders_mtime_ns
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not ORDERS_FILE.exists():
        _orders_cache = []
        _orders_mtime_ns = None
        return []
    mtime_ns = ORDERS_FILE.stat().st_mtime_ns
    if _orders_cache is not None and _orders_mtime_ns == mtime_ns:
        return list(_orders_cache)
    try:
        raw = json.loads(ORDERS_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raw = []
    orders = [_normalize_order(row) for row in (raw or []) if isinstance(row, dict)]
    _orders_cache = orders
    _orders_mtime_ns = mtime_ns
    return list(orders)


def _write_local(orders: list[dict[str, Any]]) -> None:
    global _orders_cache, _orders_mtime_ns, _orders_fp_cache
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    normalized = [_normalize_order(row) for row in orders]
    ORDERS_FILE.write_text(json.dumps(normalized, indent=2), encoding="utf-8")
    _orders_cache = normalized
    _orders_mtime_ns = ORDERS_FILE.stat().st_mtime_ns
    _orders_fp_cache = _fingerprint_from_orders(normalized)
    sync_bus.bump_orders()


def _fingerprint_from_orders(orders: list[dict[str, Any]]) -> str:
    if not orders:
        return "empty"
    newest = max(int(o.get("created_at") or 0) for o in orders)
    return f"{len(orders)}:{newest}"


def _merge_orders(
    local: list[dict[str, Any]],
    remote: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    for order in remote + local:
        oid = str(order.get("id") or "")
        if not oid:
            continue
        existing = by_id.get(oid)
        if existing is None or int(order.get("created_at") or 0) >= int(
            existing.get("created_at") or 0
        ):
            by_id[oid] = _normalize_order(order)
    return sorted(
        by_id.values(),
        key=lambda row: int(row.get("created_at") or 0),
        reverse=True,
    )


def _order_when_label(created: int) -> str:
    if not created:
        return "—"
    tz = _get_manila_tz()
    try:
        if tz:
            local = datetime.fromtimestamp(created, tz=timezone.utc).astimezone(tz)
            return local.strftime("%Y-%m-%d %H:%M:%S") + " PHT"
    except Exception:  # noqa: BLE001
        pass
    return (
        datetime.fromtimestamp(created, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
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
        "summary": "\n".join(summary_parts) if summary_parts else "—",
        "summary_lines": summary_parts,
        "lines": lines,
        "receipt_lines": receipt_lines,
    }


def build_receipt_from_formatted(formatted: dict[str, Any]) -> dict[str, Any]:
    """Build receipt UI fields from an already-formatted order (no disk re-read)."""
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
        f"Customer  {formatted.get('user_email') or '—'}",
        rule,
        f"{'Item':<24}{'Qty':>5}{'Each':>11}{'Total':>12}",
        rule,
    ]
    for line in formatted.get("receipt_lines") or []:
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


def build_receipt(order: dict[str, Any]) -> dict[str, Any]:
    """Build a saveable plain-text receipt + structured fields for the UI."""
    return build_receipt_from_formatted(_format_order(order))


async def _fetch_supabase_orders(*, limit: int = 500) -> list[dict[str, Any]]:
    supabase = await get_supabase()
    response = await (
        supabase.table("orders")
        .select("*")
        .order("created_at", desc=True)
        .limit(max(1, limit))
        .execute()
    )
    return [_normalize_order(row) for row in (response.data or [])]


async def _upsert_supabase_order(order: dict[str, Any]) -> None:
    supabase = await get_supabase()
    payload = _normalize_order(order)
    await (
        supabase.table("orders")
        .upsert(payload, on_conflict="id")
        .execute()
    )


async def _migrate_local_to_supabase(local: list[dict[str, Any]]) -> None:
    """One-shot push of local-only orders so deploy keeps history."""
    global _migrated_to_supabase
    if _migrated_to_supabase or not local:
        return
    if not credentials_configured() or _supabase_cooling_down():
        return
    try:
        remote = await asyncio.wait_for(
            _fetch_supabase_orders(limit=1000),
            timeout=_REMOTE_TIMEOUT_S,
        )
        remote_ids = {str(o.get("id") or "") for o in remote}
        missing = [o for o in local if str(o.get("id") or "") not in remote_ids]
        for order in missing:
            await asyncio.wait_for(
                _upsert_supabase_order(order),
                timeout=_REMOTE_TIMEOUT_S,
            )
        _mark_supabase_up()
        _migrated_to_supabase = True
    except Exception as error:  # noqa: BLE001
        _mark_supabase_down(error)


async def _load_merged_orders(*, limit: int = 500) -> list[dict[str, Any]]:
    global _orders_fp_cache
    local = _read_local()
    if not credentials_configured() or _supabase_cooling_down():
        merged = local
        _orders_fp_cache = _fingerprint_from_orders(merged)
        return merged[: max(0, limit)]

    try:
        remote = await asyncio.wait_for(
            _fetch_supabase_orders(limit=max(limit, 500)),
            timeout=_REMOTE_TIMEOUT_S,
        )
        _mark_supabase_up()
        merged = _merge_orders(local, remote)
        # Keep local mirror in sync for offline / fingerprint.
        if merged != local:
            _write_local(merged)
        else:
            _orders_fp_cache = _fingerprint_from_orders(merged)
        # Fire-and-forget style migration (await once; cheap if empty).
        await _migrate_local_to_supabase(local)
        return merged[: max(0, limit)]
    except Exception as error:  # noqa: BLE001
        _mark_supabase_down(error)
        _orders_fp_cache = _fingerprint_from_orders(local)
        return local[: max(0, limit)]


async def create_order(
    *,
    user_email: str,
    lines: list[dict[str, Any]],
    total: float,
) -> dict[str, Any]:
    order = _normalize_order(
        {
            "id": str(uuid.uuid4()),
            "user_email": user_email,
            "lines": lines,
            "total": round(float(total), 2),
            "created_at": int(time.time()),
        }
    )
    # Local-first so checkout never hangs on the network.
    orders = list(_read_local())
    orders.insert(0, order)
    _write_local(orders)

    if credentials_configured() and not _supabase_cooling_down():
        try:
            await asyncio.wait_for(
                _upsert_supabase_order(order),
                timeout=_REMOTE_TIMEOUT_S,
            )
            _mark_supabase_up()
        except Exception as error:  # noqa: BLE001
            _mark_supabase_down(error)
    return order


async def get_order(order_id: str) -> dict[str, Any] | None:
    target = str(order_id or "")
    if not target:
        return None
    for order in _read_local():
        if str(order.get("id") or "") == target:
            return order

    if credentials_configured() and not _supabase_cooling_down():
        try:
            supabase = await get_supabase()
            response = await asyncio.wait_for(
                supabase.table("orders").select("*").eq("id", target).limit(1).execute(),
                timeout=_REMOTE_TIMEOUT_S,
            )
            _mark_supabase_up()
            rows = response.data or []
            if rows:
                order = _normalize_order(rows[0])
                # Cache locally for next receipt view.
                local = _read_local()
                if not any(str(o.get("id")) == target for o in local):
                    local.insert(0, order)
                    _write_local(local)
                return order
        except Exception as error:  # noqa: BLE001
            _mark_supabase_down(error)
    return None


async def list_orders(*, limit: int = 50) -> list[dict[str, Any]]:
    orders = await _load_merged_orders(limit=max(limit, 50))
    return [_format_order(order) for order in orders[: max(0, limit)]]


async def list_orders_for_user(username: str, *, limit: int = 50) -> list[dict[str, Any]]:
    """Return checkout history for one storefront user (newest first)."""
    key = (username or "").strip().lower()
    if not key:
        return []
    orders = await _load_merged_orders(limit=500)
    matched = [
        order
        for order in orders
        if str(order.get("user_email") or "").strip().lower() == key
    ]
    return [_format_order(order) for order in matched[: max(0, limit)]]


def user_orders_fingerprint(username: str) -> str:
    """Cheap change detector for a single user's purchase history (local mirror)."""
    key = (username or "").strip().lower()
    if not key:
        return "empty"
    matched = [
        order
        for order in _read_local()
        if str(order.get("user_email") or "").strip().lower() == key
    ]
    if not matched:
        return "empty"
    newest = max(int(order.get("created_at") or 0) for order in matched)
    return f"{len(matched)}:{newest}"


async def user_orders_fingerprint_async(username: str) -> str:
    """Refresh mirror then return user fingerprint (for live sync)."""
    key = (username or "").strip().lower()
    if not key:
        return "empty"
    await _load_merged_orders(limit=500)
    return user_orders_fingerprint(key)


async def summarize_orders() -> dict[str, Any]:
    """Aggregate checkout totals for the Admin orders desk."""
    orders = await _load_merged_orders(limit=1000)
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
    """Cheap change detector for live Admin sync."""
    global _orders_fp_cache
    if _orders_fp_cache == "empty":
        _orders_fp_cache = _fingerprint_from_orders(_read_local())
    return _orders_fp_cache


async def orders_fingerprint_async() -> str:
    await _load_merged_orders(limit=500)
    return orders_fingerprint()


def backend_label() -> str:
    if not credentials_configured():
        return "Local file"
    if _supabase_cooling_down():
        return "Local file (Supabase paused)"
    return "Supabase + local"
