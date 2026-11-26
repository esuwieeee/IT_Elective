"""Inventory persistence: local JSON (default) or Supabase when configured."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

from postgrest import APIError

from reflex_app.currency import format_php
from reflex_app.instrument_images import image_url_for
from reflex_app.supabase_client import credentials_configured, get_supabase

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LOCAL_FILE = DATA_DIR / "inventory.json"
CATALOG_SEED = Path(__file__).resolve().parent / "catalog_seed.json"

LOW_STOCK_THRESHOLD = 5

STOCK_TAGS = ("auto", "low_stock", "out_of_stock", "normal")

DEPARTMENTS = (
    "Guitars, Basses & Fretted Instruments",
    "Keyboards, Pianos & Synthesizers",
    "Drums & Percussion",
    "Amplifiers & Effects Pedals",
    "Pro Audio, Studio & Live Sound",
    "Band, Orchestral & Traditional Instruments",
    "Essential Accessories, Cases & Maintenance",
)


def _coerce_stock_tag(tag: str) -> str:
    """Normalize legacy tags; drop overstock."""
    value = (tag or "auto").lower()
    if value == "overstock":
        return "auto"
    if value in STOCK_TAGS:
        return value
    return "auto"


def effective_stock_tag(item: dict[str, Any]) -> str:
    """In Stock / Low Stock / Out of Stock only (no Overstock)."""
    tag = _coerce_stock_tag(str(item.get("stock_tag") or "auto"))
    qty = int(item.get("stock_quantity") or 0)
    if qty <= 0:
        return "out_of_stock"
    if tag in ("low_stock", "out_of_stock", "normal"):
        return tag
    if qty <= LOW_STOCK_THRESHOLD:
        return "low_stock"
    return "normal"


def stock_tag_label(tag: str) -> str:
    return {
        "low_stock": "Low Stock",
        "out_of_stock": "Out of Stock",
        "normal": "In Stock",
        "auto": "Auto",
    }.get(tag, tag)


def _seed_items() -> list[dict[str, Any]]:
    """Load the Online Musical Instrument Store Catalog (140 PHP items)."""
    now = int(time.time())
    if not CATALOG_SEED.exists():
        return []
    catalog = json.loads(CATALOG_SEED.read_text(encoding="utf-8"))
    items: list[dict[str, Any]] = []
    for row in catalog:
        items.append(
            {
                "id": str(uuid.uuid4()),
                "name": row["name"],
                "category": row["category"],
                "description": row.get("description") or "",
                "price": float(row["price"]),
                "stock_quantity": int(row.get("stock_quantity") or 10),
                "stock_tag": str(row.get("stock_tag") or "auto"),
                "archived": False,
                "created_at": now,
                "updated_at": now,
            }
        )
    return items


def reseed_from_catalog() -> list[dict[str, Any]]:
    """Replace local inventory with the full catalog (keeps orders intact)."""
    items = [_normalize(item) for item in _seed_items()]
    _write_local(items)
    return items


def _normalize(row: dict[str, Any]) -> dict[str, Any]:
    item = {
        "id": str(row.get("id") or ""),
        "name": str(row.get("name") or "").strip(),
        "category": str(row.get("category") or "").strip(),
        "description": str(row.get("description") or "").strip(),
        "price": float(row.get("price") or 0),
        "stock_quantity": int(row.get("stock_quantity") or 0),
        "stock_tag": _coerce_stock_tag(str(row.get("stock_tag") or "auto")),
        "archived": bool(row.get("archived")),
        "created_at": int(row.get("created_at") or 0),
        "updated_at": int(row.get("updated_at") or 0),
    }
    item["effective_tag"] = effective_stock_tag(item)
    item["tag_label"] = stock_tag_label(item["effective_tag"])
    item["price_label"] = format_php(item["price"])
    item["image_url"] = image_url_for(
        item["name"], item["category"], item["description"]
    )
    return item


def _read_local() -> list[dict[str, Any]]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not LOCAL_FILE.exists():
        items = _seed_items()
        _write_local(items)
        return [_normalize(i) for i in items]
    raw = json.loads(LOCAL_FILE.read_text(encoding="utf-8"))
    # Auto-upgrade tiny demo inventories to the full 140-item catalog once.
    if len(raw) < 50 and CATALOG_SEED.exists():
        return reseed_from_catalog()
    return [_normalize(i) for i in raw]


def _write_local(items: list[dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    serializable = []
    for item in items:
        serializable.append(
            {
                "id": item["id"],
                "name": item["name"],
                "category": item["category"],
                "description": item.get("description") or "",
                "price": item["price"],
                "stock_quantity": item["stock_quantity"],
                "stock_tag": item["stock_tag"],
                "archived": item["archived"],
                "created_at": item["created_at"],
                "updated_at": item["updated_at"],
            }
        )
    LOCAL_FILE.write_text(json.dumps(serializable, indent=2), encoding="utf-8")


async def list_items(*, include_archived: bool) -> tuple[list[dict[str, Any]], str]:
    """Return items and a short status message about the backend used."""
    if credentials_configured():
        try:
            items = await _list_supabase(include_archived=include_archived)
            return items, "Supabase"
        except Exception:
            # Fall back to local file if table missing / offline
            items = _read_local()
            if not include_archived:
                items = [i for i in items if not i["archived"]]
            return items, "Local file (Supabase unavailable)"

    items = _read_local()
    if not include_archived:
        items = [i for i in items if not i["archived"]]
    return items, "Local file"


async def _list_supabase(*, include_archived: bool) -> list[dict[str, Any]]:
    supabase = await get_supabase()
    query = supabase.table("inventory").select("*").order("name")
    if not include_archived:
        query = query.eq("archived", False)
    response = await query.execute()
    return [_normalize(row) for row in (response.data or [])]


async def create_item(payload: dict[str, Any]) -> dict[str, Any]:
    now = int(time.time())
    item = _normalize(
        {
            "id": str(uuid.uuid4()),
            "name": payload["name"],
            "category": payload["category"],
            "description": payload.get("description") or "",
            "price": payload["price"],
            "stock_quantity": payload["stock_quantity"],
            "stock_tag": payload.get("stock_tag") or "auto",
            "archived": False,
            "created_at": now,
            "updated_at": now,
        }
    )
    if credentials_configured():
        try:
            await _upsert_supabase(item, insert=True)
            return item
        except Exception:
            pass
    items = _read_local()
    items.append(item)
    _write_local(items)
    return item


async def update_item(item_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    if credentials_configured():
        try:
            existing = await _get_supabase(item_id)
            if existing is None:
                return None
            updated = _normalize(
                {
                    **existing,
                    **payload,
                    "id": item_id,
                    "updated_at": int(time.time()),
                }
            )
            await _upsert_supabase(updated, insert=False)
            return updated
        except Exception:
            pass

    items = _read_local()
    for idx, item in enumerate(items):
        if item["id"] != item_id:
            continue
        merged = _normalize(
            {
                **item,
                **payload,
                "id": item_id,
                "updated_at": int(time.time()),
            }
        )
        items[idx] = merged
        _write_local(items)
        return merged
    return None


async def set_archived(item_id: str, archived: bool) -> dict[str, Any] | None:
    return await update_item(item_id, {"archived": archived})


async def get_item(item_id: str) -> dict[str, Any] | None:
    if credentials_configured():
        try:
            return await _get_supabase(item_id)
        except Exception:
            pass
    for item in _read_local():
        if item["id"] == item_id:
            return item
    return None


async def decrement_stock(item_id: str, quantity: int) -> dict[str, Any] | None:
    """Reduce stock after a successful checkout. Returns updated item or None."""
    if quantity <= 0:
        return await get_item(item_id)
    item = await get_item(item_id)
    if item is None or item.get("archived"):
        return None
    available = int(item.get("stock_quantity") or 0)
    if quantity > available:
        return None
    return await update_item(item_id, {"stock_quantity": available - quantity})


async def delete_item(item_id: str) -> bool:
    """Hard-delete (admin cleanup). Prefer archive for storefront hiding."""
    if credentials_configured():
        try:
            supabase = await get_supabase()
            await supabase.table("inventory").delete().eq("id", item_id).execute()
            return True
        except Exception:
            pass
    items = _read_local()
    next_items = [i for i in items if i["id"] != item_id]
    if len(next_items) == len(items):
        return False
    _write_local(next_items)
    return True


async def _get_supabase(item_id: str) -> dict[str, Any] | None:
    supabase = await get_supabase()
    response = (
        await supabase.table("inventory").select("*").eq("id", item_id).limit(1).execute()
    )
    rows = response.data or []
    return _normalize(rows[0]) if rows else None


async def _upsert_supabase(item: dict[str, Any], *, insert: bool) -> None:
    supabase = await get_supabase()
    row = {
        "id": item["id"],
        "name": item["name"],
        "category": item["category"],
        "description": item.get("description") or "",
        "price": item["price"],
        "stock_quantity": item["stock_quantity"],
        "stock_tag": item["stock_tag"],
        "archived": item["archived"],
        "created_at": item["created_at"],
        "updated_at": item["updated_at"],
    }
    try:
        if insert:
            await supabase.table("inventory").insert(row).execute()
        else:
            await (
                supabase.table("inventory")
                .update({k: v for k, v in row.items() if k != "id"})
                .eq("id", item["id"])
                .execute()
            )
    except APIError:
        raise
