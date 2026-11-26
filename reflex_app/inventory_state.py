"""Reflex state for Admin inventory CRUD and User storefront."""

from __future__ import annotations

import reflex as rx

from reflex_app.auth import AuthState
from reflex_app import inventory_store as store


def _parse_price(value: str) -> float | None:
    try:
        price = float(value.strip().replace("$", ""))
    except ValueError:
        return None
    if price < 0:
        return None
    return price


def _parse_qty(value: str) -> int | None:
    try:
        qty = int(value.strip())
    except ValueError:
        return None
    if qty < 0:
        return None
    return qty


class InventoryState(rx.State):
    items: list[dict] = []
    backend_label: str = ""
    error: str = ""
    success: str = ""
    loading: bool = False
    show_archived: bool = True

    # Form
    form_open: bool = False
    form_mode: str = "create"  # create | edit
    editing_id: str = ""
    form_name: str = ""
    form_category: str = ""
    form_price: str = ""
    form_stock: str = ""
    form_stock_tag: str = "auto"
    form_error: str = ""

    @rx.event
    async def load_admin_inventory(self):
        auth = await self.get_state(AuthState)
        session = auth.verified_session()
        if not session or session.get("role") != "admin":
            return rx.redirect("/login")
        await self._reload(include_archived=True)

    @rx.event
    async def load_storefront(self):
        auth = await self.get_state(AuthState)
        if not auth.verified_session():
            return rx.redirect("/login")
        await self._reload(include_archived=False)

    async def _reload(self, *, include_archived: bool):
        self.loading = True
        self.error = ""
        try:
            items, backend = await store.list_items(include_archived=include_archived)
            if include_archived and not self.show_archived:
                items = [i for i in items if not i["archived"]]
            self.items = items
            self.backend_label = backend
        except Exception as error:  # noqa: BLE001
            self.error = f"Could not load inventory: {error}"
            self.items = []
        self.loading = False

    @rx.event
    def toggle_show_archived(self):
        self.show_archived = not self.show_archived
        return InventoryState.load_admin_inventory

    @rx.event
    def open_create(self):
        self.form_mode = "create"
        self.editing_id = ""
        self.form_name = ""
        self.form_category = ""
        self.form_price = ""
        self.form_stock = ""
        self.form_stock_tag = "auto"
        self.form_error = ""
        self.form_open = True
        self.success = ""

    @rx.event
    def open_edit(self, item_id: str):
        match = next((i for i in self.items if i["id"] == item_id), None)
        if not match:
            self.error = "Item not found."
            return
        self.form_mode = "edit"
        self.editing_id = item_id
        self.form_name = str(match["name"])
        self.form_category = str(match["category"])
        self.form_price = f'{match["price"]}'
        self.form_stock = f'{match["stock_quantity"]}'
        self.form_stock_tag = str(match.get("stock_tag") or "auto")
        self.form_error = ""
        self.form_open = True
        self.success = ""

    @rx.event
    def close_form(self):
        self.form_open = False
        self.form_error = ""

    @rx.event
    def set_form_name(self, value: str):
        self.form_name = value

    @rx.event
    def set_form_category(self, value: str):
        self.form_category = value

    @rx.event
    def set_form_price(self, value: str):
        self.form_price = value

    @rx.event
    def set_form_stock(self, value: str):
        self.form_stock = value

    @rx.event
    def set_form_stock_tag(self, value: str):
        self.form_stock_tag = value

    @rx.event
    async def save_form(self):
        auth = await self.get_state(AuthState)
        verified = auth.verified_session()
        if not verified or verified.get("role") != "admin":
            return rx.redirect("/login")

        name = self.form_name.strip()
        category = self.form_category.strip()
        price = _parse_price(self.form_price)
        qty = _parse_qty(self.form_stock)
        tag = self.form_stock_tag if self.form_stock_tag in store.STOCK_TAGS else "auto"

        if not name:
            self.form_error = "Item name is required."
            return
        if not category:
            self.form_error = "Category / description is required."
            return
        if price is None:
            self.form_error = "Enter a valid price (0 or greater)."
            return
        if qty is None:
            self.form_error = "Enter a valid stock quantity (0 or greater)."
            return

        payload = {
            "name": name,
            "category": category,
            "price": price,
            "stock_quantity": qty,
            "stock_tag": tag,
        }

        try:
            if self.form_mode == "create":
                await store.create_item(payload)
                self.success = f"Added “{name}”."
            else:
                updated = await store.update_item(self.editing_id, payload)
                if not updated:
                    self.form_error = "Could not update item."
                    return rx.toast.error(self.form_error)
                self.success = f"Updated “{name}”."
        except Exception as error:  # noqa: BLE001
            self.form_error = f"Save failed: {error}"
            return rx.toast.error(self.form_error)

        self.form_open = False
        await self._reload(include_archived=True)
        return rx.toast.success(self.success)

    async def _require_admin_session(self):
        auth = await self.get_state(AuthState)
        verified = auth.verified_session()
        if not verified or verified.get("role") != "admin":
            return None
        return verified

    @rx.event
    async def archive_item(self, item_id: str):
        if not await self._require_admin_session():
            return rx.redirect("/login")
        await store.set_archived(item_id, True)
        self.success = "Item archived — hidden from the User storefront."
        await self._reload(include_archived=True)
        return rx.toast.success(self.success)

    @rx.event
    async def restore_item(self, item_id: str):
        if not await self._require_admin_session():
            return rx.redirect("/login")
        await store.set_archived(item_id, False)
        self.success = "Item restored to the storefront."
        await self._reload(include_archived=True)
        return rx.toast.success(self.success)

    @rx.event
    async def delete_item(self, item_id: str):
        if not await self._require_admin_session():
            return rx.redirect("/login")
        await store.delete_item(item_id)
        self.success = "Item permanently deleted."
        await self._reload(include_archived=True)
        return rx.toast.success(self.success)

    @rx.event
    async def set_item_tag(self, item_id: str, tag: str):
        if not await self._require_admin_session():
            return rx.redirect("/login")
        if tag not in store.STOCK_TAGS:
            return
        await store.update_item(item_id, {"stock_tag": tag})
        self.success = "Stock tag updated."
        await self._reload(include_archived=True)
        return rx.toast.success(self.success)
