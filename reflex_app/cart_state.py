"""User shopping cart and checkout business logic (rx.State)."""

from __future__ import annotations

from typing import Any

import reflex as rx

from reflex_app.auth import AuthState
from reflex_app.currency import format_php
from reflex_app import inventory_store as inventory
from reflex_app import order_store


class CartState(rx.State):
    """Cart lines live in session state; checkout writes an order and lowers stock."""

    cart_lines: list[dict[str, Any]] = []
    checkout_message: str = ""
    last_order_id: str = ""
    cart_error: str = ""
    checking_out: bool = False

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

    @rx.var
    def cart_count(self) -> int:
        return sum(int(line.get("quantity") or 0) for line in self.cart_lines)

    @rx.var
    def has_receipt(self) -> bool:
        """True when a checkout receipt exists (even if the slip is closed)."""
        return bool(self.receipt_text)

    @rx.var
    def receipt_open(self) -> bool:
        return self.receipt_visible and bool(self.receipt_text)

    @rx.var
    def cart_total(self) -> float:
        total = 0.0
        for line in self.cart_lines:
            total += float(line.get("price") or 0) * int(line.get("quantity") or 0)
        return round(total, 2)

    @rx.var
    def cart_total_label(self) -> str:
        total = 0.0
        for line in self.cart_lines:
            total += float(line.get("price") or 0) * int(line.get("quantity") or 0)
        return format_php(round(total, 2))

    @rx.var
    def cart_is_empty(self) -> bool:
        return len(self.cart_lines) == 0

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

    @rx.event
    async def add_to_cart(self, item_id: str, quantity: int = 1):
        auth = await self.get_state(AuthState)
        session = auth.verified_session()
        if not session or session.get("role") != "user":
            return rx.redirect("/login")

        self.cart_error = ""
        self.checkout_message = ""
        item = await inventory.get_item(item_id)
        if item is None or item.get("archived"):
            self.cart_error = "That product is no longer available."
            return rx.toast.error(self.cart_error)

        stock = int(item.get("stock_quantity") or 0)
        if stock <= 0:
            self.cart_error = f"“{item['name']}” is out of stock."
            return rx.toast.error(self.cart_error)

        try:
            add_qty = int(quantity)
        except (TypeError, ValueError):
            add_qty = 1
        if add_qty < 1:
            add_qty = 1

        index = self._line_index(item_id)
        lines = [dict(line) for line in self.cart_lines]
        if index >= 0:
            new_qty = int(lines[index]["quantity"]) + add_qty
            if new_qty > stock:
                self.cart_error = (
                    f"Only {stock} in stock for “{item['name']}”. "
                    "You already have the maximum in your cart."
                )
                return rx.toast.warning(self.cart_error)
            lines[index]["quantity"] = new_qty
            lines[index]["max_stock"] = stock
            lines[index]["price"] = float(item["price"])
            lines[index]["name"] = item["name"]
        else:
            if add_qty > stock:
                self.cart_error = (
                    f"Only {stock} in stock for “{item['name']}”."
                )
                return rx.toast.warning(self.cart_error)
            price = float(item["price"])
            lines.append(
                {
                    "item_id": item_id,
                    "name": item["name"],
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
        unit_label = "unit" if add_qty == 1 else "units"
        return rx.toast.success(
            f"Added {add_qty} {unit_label} of “{item['name']}” to cart"
        )

    @rx.event
    async def add_selected_qty(self, item_id: str):
        """Add the quantity chosen on the product card to the cart."""
        from reflex_app.inventory_state import InventoryState

        inv = await self.get_state(InventoryState)
        qty = 1
        for item in inv.items:
            if item.get("id") == item_id:
                try:
                    qty = int(item.get("order_qty") or 1)
                except (TypeError, ValueError):
                    qty = 1
                break
        result = await self.add_to_cart(item_id, qty)
        # reset_order_qty is a sync event helper on InventoryState — do not await.
        if not self.cart_error:
            inv.reset_order_qty(item_id)
        return result

    @rx.event
    async def increment(self, item_id: str):
        return await self.add_to_cart(item_id, 1)

    @rx.event
    async def decrement(self, item_id: str):
        auth = await self.get_state(AuthState)
        session = auth.verified_session()
        if not session or session.get("role") != "user":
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

    @rx.event
    async def remove_from_cart(self, item_id: str):
        auth = await self.get_state(AuthState)
        session = auth.verified_session()
        if not session or session.get("role") != "user":
            return rx.redirect("/login")

        self.cart_lines = [line for line in self.cart_lines if line.get("item_id") != item_id]
        self._sync_line_totals()
        self.cart_error = ""
        return rx.toast.info("Removed from cart")

    @rx.event
    def clear_cart(self):
        self.cart_lines = []
        self.cart_error = ""

    @rx.event
    async def checkout(self):
        auth = await self.get_state(AuthState)
        session = auth.verified_session()
        if not session or session.get("role") != "user":
            return rx.redirect("/login")

        if not self.cart_lines:
            self.cart_error = "Your cart is empty."
            return rx.toast.warning(self.cart_error)

        self.checking_out = True
        self.cart_error = ""
        self.checkout_message = ""

        # Re-validate stock against live inventory before finalizing.
        validated_lines: list[dict[str, Any]] = []
        for line in self.cart_lines:
            item_id = str(line["item_id"])
            qty = int(line["quantity"])
            item = await inventory.get_item(item_id)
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

        # Automatic stock deduction into the shared inventory store, then
        # append a checkout log entry for the Admin dashboard (live-polled).
        for line in validated_lines:
            updated = await inventory.decrement_stock(line["item_id"], line["quantity"])
            if updated is None:
                self.checking_out = False
                self.cart_error = (
                    f"Checkout failed while updating stock for “{line['name']}”."
                )
                return rx.toast.error(self.cart_error)

        order = order_store.create_order(
            user_email=str(session.get("username") or session.get("email") or ""),
            lines=validated_lines,
            total=total,
        )
        receipt = order_store.build_receipt(order)

        self.cart_lines = []
        self.last_order_id = order["id"]
        self.checkout_message = (
            f"Order confirmed. Total {format_php(total)}. "
            f"Reference {receipt['short_id']}…"
        )
        self.receipt_visible = True
        self.receipt_id = str(receipt["id"])
        self.receipt_short_id = str(receipt["short_id"])
        self.receipt_when = str(receipt["created_label"])
        self.receipt_email = str(receipt["user_email"])
        self.receipt_total_label = str(receipt["total_label"])
        self.receipt_item_count = int(receipt["item_count"])
        self.receipt_lines = list(receipt["receipt_lines"])
        self.receipt_text = str(receipt["receipt_text"])
        self.receipt_filename = str(receipt["receipt_filename"])
        self.checking_out = False

        # Refresh storefront stock counts after purchase.
        from reflex_app.inventory_state import InventoryState

        return [
            rx.toast.success(
                f"Checkout complete — {format_php(total)}. Receipt ready to save."
            ),
            InventoryState.load_storefront,
        ]

    @rx.event
    def download_receipt(self):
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

        return rx.download(
            data=jpg_bytes,
            filename=self.receipt_filename or "opus-pearl-receipt.jpg",
            mime_type="image/jpeg",
        )

    @rx.event
    def dismiss_receipt(self):
        self.receipt_visible = False

    @rx.event
    def show_receipt(self):
        if not self.receipt_text:
            return rx.toast.warning("No receipt available yet.")
        self.receipt_visible = True
