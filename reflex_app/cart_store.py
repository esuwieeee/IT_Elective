"""Persist shopping carts per user (local JSON first; optional Supabase sync)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from reflex_app.currency import format_php
from reflex_app.supabase_client import credentials_configured, get_supabase
from reflex_app import sync_bus

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CARTS_FILE = DATA_DIR / "carts.json"


def _normalize_line(line: dict[str, Any]) -> dict[str, Any]:
    qty = max(0, int(line.get("quantity") or 0))
    price = float(line.get("price") or 0)
    line_total = round(price * qty, 2)
    return {
        "item_id": str(line.get("item_id") or ""),
        "name": str(line.get("name") or ""),
        "price": price,
        "price_label": format_php(price),
        "quantity": qty,
        "max_stock": int(line.get("max_stock") or 0),
        "line_total": line_total,
        "line_total_label": format_php(line_total),
    }


def _normalize_lines(lines: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    cleaned: list[dict[str, Any]] = []
    for line in lines or []:
        normalized = _normalize_line(line)
        if normalized["item_id"] and normalized["quantity"] > 0:
            cleaned.append(normalized)
    return cleaned


def _read_local() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not CARTS_FILE.exists():
        return {}
    try:
        raw = json.loads(CARTS_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return raw if isinstance(raw, dict) else {}


def _write_local(payload: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CARTS_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    sync_bus.bump_carts()


def cart_fingerprint(username: str) -> str:
    key = (username or "").strip().lower()
    if not key:
        return "empty"
    if not CARTS_FILE.exists():
        return "empty"
    entry = _read_local().get(key) or {}
    updated = int(entry.get("updated_at") or 0)
    lines = entry.get("lines") or []
    return f"{updated}:{len(lines)}:{sum(int(l.get('quantity') or 0) for l in lines)}"


def save_cart_local(username: str, lines: list[dict[str, Any]]) -> None:
    """Fast synchronous local write used by Add to Chamber / qty changes."""
    key = (username or "").strip().lower()
    if not key:
        return
    normalized = _normalize_lines(lines)
    now = int(time.time())
    local = _read_local()
    local[key] = {"lines": normalized, "updated_at": now}
    _write_local(local)


def load_cart_local(username: str) -> list[dict[str, Any]]:
    key = (username or "").strip().lower()
    if not key:
        return []
    entry = _read_local().get(key) or {}
    return _normalize_lines(entry.get("lines") or [])


async def _upsert_supabase(username: str, lines: list[dict[str, Any]], updated_at: int) -> None:
    if not credentials_configured():
        return
    try:
        supabase = await get_supabase()
        await (
            supabase.table("carts")
            .upsert(
                {
                    "username": username,
                    "lines": lines,
                    "updated_at": updated_at,
                },
                on_conflict="username",
            )
            .execute()
        )
    except Exception:
        pass


async def load_cart(username: str) -> list[dict[str, Any]]:
    """Load cart: local first (instant), Supabase only if local is empty."""
    key = (username or "").strip().lower()
    if not key:
        return []

    local_lines = load_cart_local(key)
    if local_lines:
        return local_lines

    if credentials_configured():
        try:
            supabase = await get_supabase()
            response = (
                await supabase.table("carts")
                .select("lines,updated_at")
                .eq("username", key)
                .limit(1)
                .execute()
            )
            rows = response.data or []
            if rows:
                lines = _normalize_lines(rows[0].get("lines") or [])
                # Cache remotely loaded cart locally for the next open.
                save_cart_local(key, lines)
                return lines
        except Exception:
            pass

    return []


async def save_cart(username: str, lines: list[dict[str, Any]], *, sync_remote: bool = False) -> None:
    """Persist cart. Hot paths use local-only; set sync_remote on checkout/logout."""
    key = (username or "").strip().lower()
    if not key:
        return

    normalized = _normalize_lines(lines)
    now = int(time.time())
    local = _read_local()
    local[key] = {"lines": normalized, "updated_at": now}
    _write_local(local)

    if sync_remote:
        await _upsert_supabase(key, normalized, now)


async def clear_cart(username: str) -> None:
    await save_cart(username, [], sync_remote=True)
