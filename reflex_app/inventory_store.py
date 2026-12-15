"""Inventory persistence: local JSON (default) or Supabase when configured."""

from __future__ import annotations

import asyncio
import json
import re
import time
import uuid
from pathlib import Path
from typing import Any

from postgrest import APIError

from reflex_app.currency import format_php
from reflex_app.instrument_images import image_url_for
from reflex_app.supabase_client import credentials_configured, get_supabase
from reflex_app import sync_bus

# Keep Admin CRUD snappy — never block forever on a remote call.
_REMOTE_TIMEOUT_S = 2.0
# After a failed remote call, skip Supabase briefly so filters/UI stay responsive.
_SUPABASE_COOLDOWN_S = 60.0
_supabase_down_until: float = 0.0
_supabase_last_error: str = ""


def _supabase_cooling_down() -> bool:
    return time.time() < _supabase_down_until


def _mark_supabase_down(error: BaseException) -> None:
    global _supabase_down_until, _supabase_last_error
    _supabase_down_until = time.time() + _SUPABASE_COOLDOWN_S
    _supabase_last_error = f"{type(error).__name__}"


def _mark_supabase_up() -> None:
    global _supabase_down_until, _supabase_last_error
    _supabase_down_until = 0.0
    _supabase_last_error = ""


def supabase_backend_note() -> str:
    """Human-readable storage label for Admin/User UI."""
    if not credentials_configured():
        return "Local file"
    if _supabase_cooling_down():
        reason = _supabase_last_error or "unreachable"
        return f"Local file (Supabase {reason})"
    return "Supabase + local"

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LOCAL_FILE = DATA_DIR / "inventory.json"
EXTRAS_FILE = DATA_DIR / "inventory_extras.json"
CATALOG_SEED = Path(__file__).resolve().parent / "catalog_seed.json"

LOW_STOCK_THRESHOLD = 5
OVERSTOCK_THRESHOLD = 50

STOCK_TAGS = ("auto", "low_stock", "overstock", "out_of_stock", "normal")

# Columns the app wants to persist; older Supabase tables may omit some (e.g. description).
_SUPABASE_ROW_KEYS = (
    "id",
    "name",
    "category",
    "description",
    "price",
    "stock_quantity",
    "stock_tag",
    "archived",
    "custom_image",
    "created_at",
    "updated_at",
)
_supabase_omitted_columns: set[str] = set()
_MISSING_COLUMN_RE = re.compile(
    r"Could not find the '(\w+)' column|column inventory\.(\w+) does not exist",
    re.IGNORECASE,
)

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
    """Normalize stock tag values to a known STOCK_TAGS entry."""
    value = (tag or "auto").lower()
    if value in STOCK_TAGS:
        return value
    return "auto"


def effective_stock_tag(item: dict[str, Any]) -> str:
    """Resolve display tag: manual override, else quantity thresholds."""
    tag = _coerce_stock_tag(str(item.get("stock_tag") or "auto"))
    qty = int(item.get("stock_quantity") or 0)
    if qty <= 0:
        return "out_of_stock"
    if tag in ("low_stock", "overstock", "out_of_stock", "normal"):
        return tag
    # Auto: Low Stock / Overstock / In Stock from quantity.
    if qty <= LOW_STOCK_THRESHOLD:
        return "low_stock"
    if qty >= OVERSTOCK_THRESHOLD:
        return "overstock"
    return "normal"


def stock_tag_label(tag: str) -> str:
    return {
        "low_stock": "Low Stock",
        "overstock": "Overstock",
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
    custom_image = str(
        row.get("custom_image") or row.get("image_url_custom") or ""
    ).strip()
    # Ignore auto-matched paths stored by mistake under image_url.
    raw_image = str(row.get("image_url") or "").strip()
    if raw_image and not custom_image and not raw_image.startswith("/instruments/"):
        custom_image = raw_image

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
        "custom_image": custom_image,
    }
    item["effective_tag"] = effective_stock_tag(item)
    item["tag_label"] = stock_tag_label(item["effective_tag"])
    item["price_label"] = format_php(item["price"])
    item["image_url"] = custom_image or image_url_for(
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
                "custom_image": item.get("custom_image") or "",
            }
        )
    LOCAL_FILE.write_text(json.dumps(serializable, indent=2), encoding="utf-8")
    sync_bus.bump_inventory()


def _read_extras() -> dict[str, dict[str, Any]]:
    """Sidecar fields for Supabase columns the live table does not have yet."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not EXTRAS_FILE.exists():
        return {}
    try:
        raw = json.loads(EXTRAS_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if not isinstance(raw, dict):
        return {}
    return {str(key): value for key, value in raw.items() if isinstance(value, dict)}


def _write_extras(extras: dict[str, dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    EXTRAS_FILE.write_text(json.dumps(extras, indent=2), encoding="utf-8")


def _apply_extras(item: dict[str, Any]) -> dict[str, Any]:
    extras = _read_extras().get(str(item.get("id") or ""))
    if not extras:
        return item
    merged = {**item, **extras, "id": item["id"]}
    return _normalize(merged)


def _persist_omitted_fields(item: dict[str, Any]) -> None:
    """Keep omitted Supabase columns (usually description) in a local sidecar."""
    omitted = {
        key: item.get(key)
        for key in _supabase_omitted_columns
        if key in item and key != "id"
    }
    item_id = str(item.get("id") or "")
    if not item_id:
        return
    extras = _read_extras()
    if not omitted:
        # Keep custom_image even when no omitted Supabase columns.
        _persist_custom_image(item)
        return
    extras[item_id] = {**extras.get(item_id, {}), **omitted}
    _write_extras(extras)
    _persist_custom_image(item)


def _persist_custom_image(item: dict[str, Any]) -> None:
    """Store custom product image path in the extras sidecar."""
    item_id = str(item.get("id") or "")
    if not item_id:
        return
    extras = _read_extras()
    custom = str(item.get("custom_image") or "").strip()
    entry = dict(extras.get(item_id) or {})
    if custom:
        entry["custom_image"] = custom
    else:
        entry.pop("custom_image", None)
    if entry:
        extras[item_id] = entry
    elif item_id in extras:
        extras.pop(item_id, None)
    _write_extras(extras)


def _local_items(*, include_archived: bool) -> list[dict[str, Any]]:
    items = _read_local()
    if not include_archived:
        items = [i for i in items if not i["archived"]]
    return items


async def list_items(*, include_archived: bool) -> tuple[list[dict[str, Any]], str]:
    """Return items and a short status message about the backend used.

    Local file is always the responsive source of truth for Admin CRUD.
    Supabase is merged when available (with a short timeout + cooldown).
    """
    local_items = _read_local()
    if not credentials_configured():
        return _local_items(include_archived=include_archived), "Local file"

    # Don't block typing/filters while Supabase DNS/network is down.
    if _supabase_cooling_down():
        return _local_items(include_archived=include_archived), supabase_backend_note()

    try:
        remote = await asyncio.wait_for(
            _list_supabase(include_archived=True),
            timeout=_REMOTE_TIMEOUT_S,
        )
        _mark_supabase_up()
        by_id = {str(item["id"]): item for item in remote}
        for item in local_items:
            item_id = str(item["id"])
            remote_item = by_id.get(item_id)
            if remote_item is None or int(item.get("updated_at") or 0) >= int(
                remote_item.get("updated_at") or 0
            ):
                by_id[item_id] = item
        items = sorted(by_id.values(), key=lambda row: str(row.get("name") or ""))
        if not include_archived:
            items = [i for i in items if not i["archived"]]
        return items, "Supabase + local"
    except Exception as error:  # noqa: BLE001
        _mark_supabase_down(error)
        return _local_items(include_archived=include_archived), supabase_backend_note()


async def _list_supabase(*, include_archived: bool) -> list[dict[str, Any]]:
    supabase = await get_supabase()
    query = supabase.table("inventory").select("*").order("name")
    if not include_archived:
        query = query.eq("archived", False)
    response = await query.execute()
    return [_apply_extras(_normalize(row)) for row in (response.data or [])]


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
            "custom_image": str(payload.get("custom_image") or "").strip(),
            "archived": False,
            "created_at": now,
            "updated_at": now,
        }
    )
    # Always persist locally first so Admin save never hangs on the network.
    items = _read_local()
    items.append(item)
    _write_local(items)
    _persist_custom_image(item)

    if credentials_configured() and not _supabase_cooling_down():
        try:
            await asyncio.wait_for(
                _upsert_supabase(item, insert=True),
                timeout=_REMOTE_TIMEOUT_S,
            )
            _mark_supabase_up()
            _persist_omitted_fields(item)
        except Exception as error:  # noqa: BLE001
            _mark_supabase_down(error)
    return item


async def update_item(item_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    items = _read_local()
    local_match: dict[str, Any] | None = None
    local_idx = -1
    for idx, item in enumerate(items):
        if item["id"] != item_id:
            continue
        local_match = item
        local_idx = idx
        break

    existing = local_match
    if (
        existing is None
        and credentials_configured()
        and not _supabase_cooling_down()
    ):
        try:
            existing = await asyncio.wait_for(
                _get_supabase(item_id),
                timeout=_REMOTE_TIMEOUT_S,
            )
            _mark_supabase_up()
        except Exception as error:  # noqa: BLE001
            _mark_supabase_down(error)
            existing = None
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

    if local_idx >= 0:
        items[local_idx] = updated
    else:
        items.append(updated)
    _write_local(items)
    _persist_custom_image(updated)

    if credentials_configured() and not _supabase_cooling_down():
        try:
            await asyncio.wait_for(
                _upsert_supabase(updated, insert=False),
                timeout=_REMOTE_TIMEOUT_S,
            )
            _mark_supabase_up()
            _persist_omitted_fields(updated)
        except Exception as error:  # noqa: BLE001
            _mark_supabase_down(error)
    return updated


async def set_archived(item_id: str, archived: bool) -> dict[str, Any] | None:
    return await update_item(item_id, {"archived": archived})


async def get_item(item_id: str) -> dict[str, Any] | None:
    """Resolve one item from Supabase when present, else local file.

    Important: a remote miss must fall through to local. On Render the disk
    starts empty and auto-seeds catalog rows with local-only IDs; checkout
    used to fail with "updating stock" because None from Supabase was
    returned immediately.
    """
    if credentials_configured() and not _supabase_cooling_down():
        try:
            remote = await asyncio.wait_for(
                _get_supabase(item_id),
                timeout=_REMOTE_TIMEOUT_S,
            )
            if remote is not None:
                _mark_supabase_up()
                return remote
        except Exception as error:  # noqa: BLE001
            _mark_supabase_down(error)
    for item in _read_local():
        if item["id"] == item_id:
            return item
    return None


def inventory_fingerprint() -> str:
    """Cheap change detector for live sync (local file mtime/size)."""
    if LOCAL_FILE.exists():
        stat = LOCAL_FILE.stat()
        return f"local:{stat.st_mtime_ns}:{stat.st_size}"
    return "empty"


async def inventory_change_token() -> str:
    """Detect inventory changes for local file and/or Supabase."""
    local_fp = inventory_fingerprint()
    if not credentials_configured() or _supabase_cooling_down():
        return local_fp
    try:
        supabase = await get_supabase()
        response = await asyncio.wait_for(
            supabase.table("inventory")
            .select("updated_at")
            .order("updated_at", desc=True)
            .limit(1)
            .execute(),
            timeout=_REMOTE_TIMEOUT_S,
        )
        rows = response.data or []
        latest = int(rows[0].get("updated_at") or 0) if rows else 0
        _mark_supabase_up()
        return f"supabase:{latest}|{local_fp}"
    except Exception as error:  # noqa: BLE001
        _mark_supabase_down(error)
        return f"supabase-fallback|{local_fp}"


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


async def decrement_stocks(deltas: list[tuple[str, int]]) -> bool:
    """Apply several stock deductions; always persist locally, sync remote when possible."""
    cleaned = [(str(item_id), int(qty)) for item_id, qty in deltas if int(qty) > 0]
    if not cleaned:
        return True

    # Resolve current rows (remote preferred, local fallback) then one local write.
    resolved: list[tuple[str, int, dict[str, Any]]] = []
    for item_id, qty in cleaned:
        item = await get_item(item_id)
        if item is None or item.get("archived"):
            return False
        available = int(item.get("stock_quantity") or 0)
        if qty > available:
            return False
        resolved.append((item_id, qty, item))

    items = _read_local()
    by_id = {item["id"]: idx for idx, item in enumerate(items)}
    now = int(time.time())
    for item_id, qty, item in resolved:
        updated = _normalize(
            {
                **item,
                "stock_quantity": int(item.get("stock_quantity") or 0) - qty,
                "updated_at": now,
            }
        )
        idx = by_id.get(item_id)
        if idx is None:
            items.append(updated)
            by_id[item_id] = len(items) - 1
        else:
            items[idx] = updated
    _write_local(items)

    if credentials_configured() and not _supabase_cooling_down():
        for item_id, _qty, _prior in resolved:
            idx = by_id[item_id]
            try:
                await asyncio.wait_for(
                    _upsert_supabase(items[idx], insert=False),
                    timeout=_REMOTE_TIMEOUT_S,
                )
                _mark_supabase_up()
            except Exception as error:  # noqa: BLE001
                # Local stock already moved; keep checkout unblocked on Render.
                _mark_supabase_down(error)
                break
    return True


async def delete_item(item_id: str) -> bool:
    """Hard-delete (admin cleanup). Prefer archive for storefront hiding."""
    deleted = False
    if credentials_configured():
        try:
            supabase = await get_supabase()
            await supabase.table("inventory").delete().eq("id", item_id).execute()
            deleted = True
        except Exception:
            pass
    if not deleted:
        items = _read_local()
        next_items = [i for i in items if i["id"] != item_id]
        if len(next_items) == len(items):
            return False
        _write_local(next_items)
        deleted = True
    extras = _read_extras()
    if item_id in extras:
        extras.pop(item_id, None)
        _write_extras(extras)
    return deleted


async def _get_supabase(item_id: str) -> dict[str, Any] | None:
    supabase = await get_supabase()
    response = (
        await supabase.table("inventory").select("*").eq("id", item_id).limit(1).execute()
    )
    rows = response.data or []
    if not rows:
        return None
    return _apply_extras(_normalize(rows[0]))


def _supabase_row(item: dict[str, Any]) -> dict[str, Any]:
    row = {
        "id": item["id"],
        "name": item["name"],
        "category": item["category"],
        "description": item.get("description") or "",
        "price": item["price"],
        "stock_quantity": item["stock_quantity"],
        "stock_tag": item["stock_tag"],
        "archived": item["archived"],
        "custom_image": str(item.get("custom_image") or "").strip(),
        "created_at": item["created_at"],
        "updated_at": item["updated_at"],
    }
    for key in _supabase_omitted_columns:
        row.pop(key, None)
    return row


def _note_missing_supabase_column(error: APIError) -> str | None:
    payload = getattr(error, "args", [None])[0]
    message = ""
    if isinstance(payload, dict):
        message = str(payload.get("message") or "")
    else:
        message = str(error)
    match = _MISSING_COLUMN_RE.search(message)
    if not match:
        return None
    return match.group(1) or match.group(2)


async def _upsert_supabase(item: dict[str, Any], *, insert: bool) -> None:
    """Write to Supabase, omitting columns the live table does not support yet."""
    supabase = await get_supabase()
    # Retry a few times as we discover older schemas missing optional columns.
    for _ in range(len(_SUPABASE_ROW_KEYS)):
        row = _supabase_row(item)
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
            return
        except APIError as error:
            missing = _note_missing_supabase_column(error)
            if not missing or missing in _supabase_omitted_columns:
                raise
            _supabase_omitted_columns.add(missing)
    raise RuntimeError("Supabase inventory schema is missing required columns.")
