"""User shopping cart, checkout, purchase history, and live sync."""

from __future__ import annotations

import asyncio
import base64
import json
from datetime import datetime
from typing import Any

import reflex as rx

from reflex_app.auth import AuthState
from reflex_app.currency import format_php
from reflex_app import cart_store
from reflex_app import inventory_store as inventory
from reflex_app import order_store
from reflex_app import sync_bus

# Shared live-sync cadence for User + Admin (ms) — moment ticker backup.
LIVE_SYNC_INTERVAL_MS = 1000
_POLL_INTERVAL_S = 1.0


class CartState(rx.State):
    """Persisted cart + checkout; purchase history live-synced for the User."""

    cart_lines: list[dict[str, Any]] = []
    checkout_message: str = ""
    last_order_id: str = ""
    cart_error: str = ""
    checking_out: bool = False
    confirm_open: bool = False

    # Purchase history (live-synced).
    purchase_history: list[dict[str, Any]] = []
    history_note: str = ""

    # Live sync UI.
    sync_note: str = "Waiting for first sync…"
    last_synced_label: str = ""
    live_update_flash: bool = False

    # Backend-only fingerprints + poll guard (not sent to the browser).
    _last_inventory_fp: str = ""
    _last_orders_fp: str = ""
    _last_cart_fp: str = ""
    _last_inventory_rev: int = -1
    _last_orders_rev: int = -1
    _last_carts_rev: int = -1
    _sync_busy: bool = False
    _sync_generation: int = 0
    _hydrated: bool = False

    # Last successful checkout receipt (shown + downloadable).
    receipt_visible: bool = False
    receipt_id: str = ""
    receipt_short_id: str = ""
    receipt_when: str = ""
    receipt_email: str = ""
    receipt_total_label: str = ""
    receipt_item_count: int = 0
    receipt_lines: list[dict[str, Any]] = []
    receipt_text: str = ""
    receipt_filename: str = ""

    @rx.var(cache=True)
    def cart_count(self) -> int:
        return sum(int(line.get("quantity") or 0) for line in self.cart_lines)

    @rx.var(cache=True)
    def has_receipt(self) -> bool:
        return bool(self.receipt_text)

    @rx.var(cache=True)
    def receipt_open(self) -> bool:
        return self.receipt_visible and bool(self.receipt_text)

    @rx.var(cache=True)
    def cart_total(self) -> float:
        total = 0.0
        for line in self.cart_lines:
            total += float(line.get("price") or 0) * int(line.get("quantity") or 0)
        return round(total, 2)

    @rx.var(cache=True)
    def cart_total_label(self) -> str:
        total = 0.0
        for line in self.cart_lines:
            total += float(line.get("price") or 0) * int(line.get("quantity") or 0)
        return format_php(round(total, 2))

    @rx.var(cache=True)
    def cart_is_empty(self) -> bool:
        return len(self.cart_lines) == 0

    @rx.var(cache=True)
    def history_count(self) -> int:
        return len(self.purchase_history)

    @rx.var(cache=True)
    def has_purchase_history(self) -> bool:
        return len(self.purchase_history) > 0

    def _line_index(self, item_id: str) -> int:
        for index, line in enumerate(self.cart_lines):
            if line.get("item_id") == item_id:
                return index
        return -1

    def _sync_line_totals(self) -> None:
        updated: list[dict[str, Any]] = []
        for line in self.cart_lines:
            qty = int(line.get("quantity") or 0)
            price = float(line.get("price") or 0)
            line_total = round(price * qty, 2)
            updated.append(
                {
                    **line,
                    "quantity": qty,
                    "price": price,
                    "price_label": format_php(price),
                    "line_total": line_total,
                    "line_total_label": format_php(line_total),
                }
            )
        self.cart_lines = updated

    async def _require_user(self) -> dict[str, str] | None:
        auth = await self.get_state(AuthState)
        session = auth.verified_session()
        if not session or session.get("role") != "user":
            return None
        return session

    def _username(self, session: dict[str, str]) -> str:
        return str(session.get("username") or session.get("email") or "").strip()

    def _persist_cart_fast(self, username: str) -> None:
        """Local-only cart save so Add to Chamber stays snappy."""
        cart_store.save_cart_local(username, list(self.cart_lines))
        self._last_cart_fp = cart_store.cart_fingerprint(username)

    def _apply_item_to_cart(self, item: dict[str, Any], add_qty: int) -> str | None:
        """Mutate cart from an in-memory item. Returns error message or None."""
        item_id = str(item.get("id") or "")
        if not item_id or item.get("archived"):
            return "That product is no longer available."

        stock = int(item.get("stock_quantity") or 0)
        name = str(item.get("name") or "Item")
        if stock <= 0:
            return f"“{name}” is out of stock."

        try:
            add_qty = int(add_qty)
        except (TypeError, ValueError):
            add_qty = 1
        if add_qty < 1:
            add_qty = 1

        index = self._line_index(item_id)
        lines = [dict(line) for line in self.cart_lines]
        if index >= 0:
            new_qty = int(lines[index]["quantity"]) + add_qty
            if new_qty > stock:
                return (
                    f"Only {stock} in stock for “{name}”. "
                    "You already have the maximum in your cart."
                )
            lines[index]["quantity"] = new_qty
            lines[index]["max_stock"] = stock
            lines[index]["price"] = float(item["price"])
            lines[index]["name"] = name
        else:
            if add_qty > stock:
                return f"Only {stock} in stock for “{name}”."
            price = float(item["price"])
            lines.append(
                {
                    "item_id": item_id,
                    "name": name,
                    "price": price,
                    "price_label": format_php(price),
                    "quantity": add_qty,
                    "max_stock": stock,
                    "line_total": round(price * add_qty, 2),
                    "line_total_label": format_php(round(price * add_qty, 2)),
                }
            )
        self.cart_lines = lines
        self._sync_line_totals()
        return None

    @rx.event
    async def load_user_session_data(self):
        """Load persisted cart + purchase history when the storefront opens."""
        session = await self._require_user()
        if not session:
            return rx.redirect("/login")
        username = self._username(session)
        self.cart_lines = await cart_store.load_cart(username)
        self._sync_line_totals()
        self._last_cart_fp = cart_store.cart_fingerprint(username)
        self.purchase_history = await order_store.list_orders_for_user(
            username, limit=100
        )
        self._last_orders_fp = await order_store.user_orders_fingerprint_async(
            username
        )
        self._last_inventory_fp = await inventory.inventory_change_token()
        self._last_inventory_rev = sync_bus.inventory_revision()
        self._last_orders_rev = sync_bus.orders_revision()
        self._last_carts_rev = sync_bus.carts_revision()
        self.last_synced_label = datetime.now().strftime("%H:%M:%S")
        self.sync_note = "Cart & purchase history loaded."
        self.history_note = (
            f"{len(self.purchase_history)} purchase(s) on record."
            if self.purchase_history
            else "No purchases yet."
        )
        self._hydrated = True

    @rx.event(background=True)
    async def run_live_sync(self):
        """Keep storefront stock / cart / history fresh while the User is online."""
        async with self:
            self._sync_generation += 1
            my_gen = self._sync_generation

        await self._sync_once()
        while True:
            await asyncio.sleep(_POLL_INTERVAL_S)
            async with self:
                if self._sync_generation != my_gen:
                    return
            await self._sync_once()

    @rx.event(background=True)
    async def poll_user_sync(self):
        """One-shot refresh (manual)."""
        await self._sync_once()

    @rx.event(background=True)
    async def on_sync_tick(self, _date: str):
        """Moment ticker callback (receives the updated date string)."""
        await self._sync_once()

    async def _sync_once(self) -> None:
        """Background refresh of stock, cart, and purchase history."""
        from reflex_app.inventory_state import InventoryState

        async with self:
            if self._sync_busy:
                return
            self._sync_busy = True
            session = await self._require_user()
            if not session:
                self._sync_busy = False
                return
            username = self._username(session)
            checking_out = bool(self.checking_out)
            prev_inv_fp = self._last_inventory_fp
            prev_orders_fp = self._last_orders_fp
            prev_cart_fp = self._last_cart_fp
            prev_inv_rev = self._last_inventory_rev
            prev_orders_rev = self._last_orders_rev
            prev_carts_rev = self._last_carts_rev
            was_hydrated = bool(self._hydrated)
            inv_state = await self.get_state(InventoryState)
            prior_qty = {
                str(item.get("id")): int(item.get("order_qty") or 1)
                for item in inv_state.items
                if item.get("id")
            }

        inv_rev, orders_rev, carts_rev = sync_bus.snapshot()

        try:
            orders_fp = await order_store.user_orders_fingerprint_async(username)
            cart_fp = cart_store.cart_fingerprint(username)
            inv_fp = await inventory.inventory_change_token()

            inventory_changed = (
                not was_hydrated
                or prev_inv_fp == ""
                or inv_fp != prev_inv_fp
                or (prev_inv_rev >= 0 and inv_rev != prev_inv_rev)
            )
            orders_changed = (
                not was_hydrated
                or prev_orders_fp == ""
                or orders_fp != prev_orders_fp
                or (prev_orders_rev >= 0 and orders_rev != prev_orders_rev)
            )
            cart_changed = (
                not was_hydrated
                or prev_cart_fp == ""
                or cart_fp != prev_cart_fp
                or (prev_carts_rev >= 0 and carts_rev != prev_carts_rev)
            )

            enriched = None
            backend = ""
            if inventory_changed:
                items, backend = await inventory.list_items(include_archived=False)
                enriched = []
                for item in items:
                    item_id = str(item.get("id") or "")
                    stock = int(item.get("stock_quantity") or 0)
                    qty = prior_qty.get(item_id, 1)
                    if stock > 0:
                        qty = max(1, min(qty, stock))
                    else:
                        qty = 1
                    enriched.append({**item, "order_qty": qty})

            history = None
            if orders_changed:
                history = await order_store.list_orders_for_user(username, limit=100)

            cart_lines = None
            if cart_changed and not checking_out:
                cart_lines = await cart_store.load_cart(username)

            changed = was_hydrated and (
                inventory_changed or orders_changed or cart_changed
            )
        except Exception as error:  # noqa: BLE001
            async with self:
                self.sync_note = f"Sync paused: {error}"
                self.live_update_flash = False
                self._sync_busy = False
            return

        async with self:
            inv_state = await self.get_state(InventoryState)
            if enriched is not None:
                inv_state.items = enriched
                inv_state.backend_label = backend
                inv_state.error = ""
                inv_state.recompute_catalog()
                self._last_inventory_fp = inv_fp
                self._last_inventory_rev = sync_bus.inventory_revision()

            if history is not None:
                self.purchase_history = history
                self._last_orders_fp = orders_fp
                self._last_orders_rev = sync_bus.orders_revision()
                self.history_note = (
                    f"{len(self.purchase_history)} purchase(s) on record."
                    if self.purchase_history
                    else "No purchases yet."
                )

            if cart_lines is not None and not self.checking_out:
                self.cart_lines = cart_lines
                self._sync_line_totals()
                self._last_cart_fp = cart_fp
                self._last_carts_rev = sync_bus.carts_revision()

            if changed:
                self.live_update_flash = True
                self.sync_note = "Live update — stock, cart, or history changed."
            else:
                self.live_update_flash = False
                self.sync_note = "Live — store & purchase history."

            self.last_synced_label = datetime.now().strftime("%H:%M:%S")
            self._hydrated = True
            self._sync_busy = False

    @rx.event
    async def add_to_cart(self, item_id: str, quantity: int = 1):
        session = await self._require_user()
        if not session:
            return rx.redirect("/login")

        self.cart_error = ""
        self.checkout_message = ""

        # Prefer in-memory storefront item to avoid a network round-trip.
        from reflex_app.inventory_state import InventoryState

        inv = await self.get_state(InventoryState)
        item = next((i for i in inv.items if i.get("id") == item_id), None)
        if item is None:
            item = await inventory.get_item(item_id)
        if item is None:
            self.cart_error = "That product is no longer available."
            return rx.toast.error(self.cart_error)

        try:
            add_qty = int(quantity)
        except (TypeError, ValueError):
            add_qty = 1

        error = self._apply_item_to_cart(item, add_qty)
        if error:
            self.cart_error = error
            return rx.toast.warning(error) if "stock" in error.lower() else rx.toast.error(
                error
            )

        self._persist_cart_fast(self._username(session))
        unit_label = "unit" if add_qty == 1 else "units"
        return rx.toast.success(
            f"Added {add_qty} {unit_label} of “{item['name']}” to cart"
        )

    @rx.event
    async def add_selected_qty(self, item_id: str):
        """Add the quantity chosen on the product card to the cart (single round-trip)."""
        session = await self._require_user()
        if not session:
            return rx.redirect("/login")

        from reflex_app.inventory_state import InventoryState

        inv = await self.get_state(InventoryState)
        self.cart_error = ""
        self.checkout_message = ""

        item = None
        qty = 1
        for candidate in inv.items:
            if candidate.get("id") != item_id:
                continue
            item = candidate
            try:
                qty = int(candidate.get("order_qty") or 1)
            except (TypeError, ValueError):
                qty = 1
            break

        if item is None:
            item = await inventory.get_item(item_id)
        if item is None:
            self.cart_error = "That product is no longer available."
            return rx.toast.error(self.cart_error)

        error = self._apply_item_to_cart(item, qty)
        if error:
            self.cart_error = error
            return rx.toast.warning(error) if "stock" in error.lower() else rx.toast.error(
                error
            )

        self._persist_cart_fast(self._username(session))
        inv.reset_order_qty(item_id)
        unit_label = "unit" if qty == 1 else "units"
        return rx.toast.success(
            f"Added {qty} {unit_label} of “{item['name']}” to cart"
        )

    @rx.event
    async def increment(self, item_id: str):
        return await self.add_to_cart(item_id, 1)

    @rx.event
    async def decrement(self, item_id: str):
        session = await self._require_user()
        if not session:
            return rx.redirect("/login")

        index = self._line_index(item_id)
        if index < 0:
            return
        lines = [dict(line) for line in self.cart_lines]
        qty = int(lines[index]["quantity"]) - 1
        if qty <= 0:
            lines.pop(index)
        else:
            lines[index]["quantity"] = qty
        self.cart_lines = lines
        self._sync_line_totals()
        self.cart_error = ""
        self._persist_cart_fast(self._username(session))

    @rx.event
    async def remove_from_cart(self, item_id: str):
        session = await self._require_user()
        if not session:
            return rx.redirect("/login")

        self.cart_lines = [
            line for line in self.cart_lines if line.get("item_id") != item_id
        ]
        self._sync_line_totals()
        self.cart_error = ""
        self._persist_cart_fast(self._username(session))
        return rx.toast.info("Removed from cart")

    @rx.event
    async def clear_cart(self):
        session = await self._require_user()
        if not session:
            return rx.redirect("/login")
        self.cart_lines = []
        self.cart_error = ""
        await cart_store.clear_cart(self._username(session))
        self._last_cart_fp = cart_store.cart_fingerprint(self._username(session))

    @rx.event
    def open_confirm_checkout(self):
        if not self.cart_lines:
            self.cart_error = "Your cart is empty."
            return rx.toast.warning(self.cart_error)
        self.confirm_open = True
        self.cart_error = ""

    @rx.event
    def close_confirm_checkout(self):
        self.confirm_open = False

    @rx.event
    def set_confirm_open(self, is_open: bool):
        self.confirm_open = bool(is_open)

    @rx.event
    async def confirm_checkout(self):
        self.confirm_open = False
        return CartState.checkout

    @rx.event
    async def checkout(self):
        session = await self._require_user()
        if not session:
            return rx.redirect("/login")

        if not self.cart_lines:
            self.cart_error = "Your cart is empty."
            self.checking_out = False
            return rx.toast.warning(self.cart_error)

        self.checking_out = True
        self.cart_error = ""
        self.checkout_message = ""
        username = self._username(session)

        # One inventory snapshot for validation (avoids N get_item round-trips).
        items, _backend = await inventory.list_items(include_archived=False)
        by_id = {str(item.get("id")): item for item in items}

        validated_lines: list[dict[str, Any]] = []
        for line in self.cart_lines:
            item_id = str(line["item_id"])
            qty = int(line["quantity"])
            item = by_id.get(item_id)
            if item is None or item.get("archived"):
                self.checking_out = False
                self.cart_error = f"“{line.get('name')}” is no longer available."
                return rx.toast.error(self.cart_error)
            stock = int(item.get("stock_quantity") or 0)
            if qty > stock:
                self.checking_out = False
                self.cart_error = (
                    f"Not enough stock for “{item['name']}” "
                    f"(requested {qty}, available {stock})."
                )
                return rx.toast.error(self.cart_error)
            validated_lines.append(
                {
                    "item_id": item_id,
                    "name": item["name"],
                    "price": float(item["price"]),
                    "quantity": qty,
                    "line_total": round(float(item["price"]) * qty, 2),
                }
            )

        total = round(sum(line["line_total"] for line in validated_lines), 2)
        deltas = [(line["item_id"], line["quantity"]) for line in validated_lines]
        ok = await inventory.decrement_stocks(deltas)
        if not ok:
            self.checking_out = False
            self.cart_error = "Checkout failed while updating stock."
            return rx.toast.error(self.cart_error)

        order = await order_store.create_order(
            user_email=username,
            lines=validated_lines,
            total=total,
        )
        receipt = order_store.build_receipt(order)

        self.cart_lines = []
        await cart_store.clear_cart(username)
        self._last_cart_fp = cart_store.cart_fingerprint(username)

        self.purchase_history = await order_store.list_orders_for_user(
            username, limit=100
        )
        self._last_orders_fp = await order_store.user_orders_fingerprint_async(
            username
        )
        self.history_note = f"{len(self.purchase_history)} purchase(s) on record."

        self.last_order_id = order["id"]
        self.checkout_message = (
            f"Order confirmed. Total {format_php(total)}. "
            f"Reference {receipt['short_id']}…"
        )
        self._apply_receipt(receipt)
        self.checking_out = False
        self._last_inventory_fp = await inventory.inventory_change_token()

        from reflex_app.inventory_state import InventoryState

        return [
            rx.toast.success(
                f"Checkout complete — {format_php(total)}. Receipt ready to save."
            ),
            InventoryState.load_storefront,
        ]

    @rx.event
    def download_receipt(self):
        """Save receipt JPEG in a mobile-safe way.

        ``rx.download(data=bytes)`` builds a data: URL. Mobile Safari (and many
        in-app browsers) block or ignore those downloads. Instead we ship the
        JPEG as base64, rebuild a Blob in the browser, then use the Web Share
        sheet when available, or a Blob object-URL download / open fallback.
        """
        if not self.receipt_text and not self.receipt_lines:
            return rx.toast.warning("No receipt available to save yet.")
        from reflex_app.receipt_image import render_receipt_jpg

        try:
            jpg_bytes = render_receipt_jpg(
                {
                    "id": self.receipt_id,
                    "short_id": self.receipt_short_id,
                    "created_label": self.receipt_when,
                    "user_email": self.receipt_email,
                    "total_label": self.receipt_total_label,
                    "item_count": self.receipt_item_count,
                    "receipt_lines": self.receipt_lines,
                }
            )
        except Exception as error:  # noqa: BLE001
            return rx.toast.error(f"Could not build receipt image: {error}")

        filename = self.receipt_filename or "opus-pearl-receipt.jpg"
        b64 = base64.b64encode(jpg_bytes).decode("ascii")
        script = f"""
        (async () => {{
          const b64 = {json.dumps(b64)};
          const filename = {json.dumps(filename)};
          const bin = atob(b64);
          const bytes = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
          const blob = new Blob([bytes], {{ type: "image/jpeg" }});
          const file = new File([blob], filename, {{ type: "image/jpeg" }});
          try {{
            if (navigator.canShare && navigator.canShare({{ files: [file] }})) {{
              await navigator.share({{
                files: [file],
                title: "Opus & Pearl receipt",
                text: "Store sales receipt",
              }});
              return;
            }}
          }} catch (err) {{
            if (err && err.name === "AbortError") return;
          }}
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = filename;
          a.rel = "noopener";
          a.style.display = "none";
          document.body.appendChild(a);
          a.click();
          a.remove();
          const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent)
            || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
          if (isIOS) {{
            // iOS often ignores <a download>; open the image so Save Image works.
            window.open(url, "_blank", "noopener,noreferrer");
          }}
          setTimeout(() => URL.revokeObjectURL(url), 120000);
        }})().catch((err) => console.error("receipt save failed", err));
        """
        return [
            rx.call_script(script),
            rx.toast.success(
                "Receipt ready — use Share/Save Image if a file did not download."
            ),
        ]

    def _apply_receipt(self, receipt: dict[str, Any]) -> None:
        self.receipt_visible = True
        self.receipt_id = str(receipt.get("id") or "")
        self.receipt_short_id = str(receipt.get("short_id") or "")
        self.receipt_when = str(receipt.get("created_label") or "")
        self.receipt_email = str(receipt.get("user_email") or "")
        self.receipt_total_label = str(receipt.get("total_label") or "")
        self.receipt_item_count = int(receipt.get("item_count") or 0)
        self.receipt_lines = list(receipt.get("receipt_lines") or [])
        self.receipt_text = str(receipt.get("receipt_text") or "")
        self.receipt_filename = str(receipt.get("receipt_filename") or "")

    @rx.event
    def dismiss_receipt(self):
        self.receipt_visible = False

    @rx.event
    def show_receipt(self):
        if not self.receipt_text:
            return rx.toast.warning("No receipt available yet.")
        self.receipt_visible = True

    @rx.event
    async def view_order_receipt(self, order_id: str):
        """Open the paper receipt for a purchase-history order (in-memory first)."""
        session = await self._require_user()
        if not session:
            return rx.redirect("/login")

        target = str(order_id or "")
        username = self._username(session).lower()

        # Prefer already-loaded history rows — avoids disk/network on click.
        match = next(
            (row for row in self.purchase_history if str(row.get("id") or "") == target),
            None,
        )
        if match is not None:
            owner = str(match.get("user_email") or "").strip().lower()
            if owner and owner != username:
                return rx.toast.error("That order does not belong to your account.")
            receipt = order_store.build_receipt_from_formatted(match)
            self._apply_receipt(receipt)
            self.last_order_id = target
            return

        order = await order_store.get_order(target)
        if order is None:
            return rx.toast.error("Order not found.")

        owner = str(order.get("user_email") or "").strip().lower()
        if owner != username:
            return rx.toast.error("That order does not belong to your account.")

        receipt = order_store.build_receipt(order)
        self._apply_receipt(receipt)
        self.last_order_id = target
