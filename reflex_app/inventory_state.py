"""Reflex state for Admin inventory CRUD and User storefront."""

from __future__ import annotations

import reflex as rx

from reflex_app.auth import AuthState
from reflex_app.currency import parse_money
from reflex_app import inventory_store as store
from reflex_app.inventory_store import DEPARTMENTS


def _parse_price(value: str) -> float | None:
    return parse_money(value)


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

    # Storefront filters
    category_filter: str = "All"
    search_query: str = ""
    departments: list[str] = list(DEPARTMENTS)

    # Admin desk filters
    admin_search: str = ""
    admin_department: str = "All"
    admin_stock_filter: str = "All"  # All | normal | low_stock | out_of_stock
    admin_status_filter: str = "All"  # All | active | archived

    # Form
    form_open: bool = False
    form_mode: str = "create"  # create | edit
    editing_id: str = ""
    form_name: str = ""
    form_category: str = ""
    form_description: str = ""
    form_price: str = ""
    form_stock: str = ""
    form_stock_tag: str = "auto"
    form_error: str = ""

    @rx.var
    def visible_items(self) -> list[dict]:
        """Apply department + search filters for the User storefront."""
        query = self.search_query.strip().lower()
        selected = self.category_filter
        results: list[dict] = []
        for item in self.items:
            if selected not in ("", "All") and item.get("category") != selected:
                continue
            if query:
                hay = (
                    f"{item.get('name', '')} {item.get('category', '')} "
                    f"{item.get('description', '')}"
                ).lower()
                if query not in hay:
                    continue
            results.append(item)
        return results

    @rx.var
    def visible_count(self) -> int:
        return len(self.visible_items)

    @rx.var
    def admin_visible_items(self) -> list[dict]:
        """Department / stock / status / search filters for the Admin inventory table."""
        query = self.admin_search.strip().lower()
        dept = self.admin_department
        stock = self.admin_stock_filter
        status = self.admin_status_filter
        results: list[dict] = []
        for item in self.items:
            if dept not in ("", "All") and item.get("category") != dept:
                continue
            if status == "active" and item.get("archived"):
                continue
            if status == "archived" and not item.get("archived"):
                continue
            tag = str(item.get("effective_tag") or "")
            if stock not in ("", "All") and tag != stock:
                continue
            if query:
                hay = (
                    f"{item.get('name', '')} {item.get('category', '')} "
                    f"{item.get('description', '')}"
                ).lower()
                if query not in hay:
                    continue
            results.append(item)
        return results

    @rx.var
    def admin_visible_count(self) -> int:
        return len(self.admin_visible_items)

    @rx.event
    def set_admin_search(self, value: str):
        self.admin_search = value

    @rx.event
    def set_admin_department(self, value: str):
        self.admin_department = value or "All"

    @rx.event
    def set_admin_stock_filter(self, value: str):
        self.admin_stock_filter = value or "All"

    @rx.event
    def set_admin_status_filter(self, value: str):
        self.admin_status_filter = value or "All"

    @rx.event
    def clear_admin_filters(self):
        self.admin_search = ""
        self.admin_department = "All"
        self.admin_stock_filter = "All"
        self.admin_status_filter = "All"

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
            # Preserve in-progress order quantities across storefront refreshes.
            prior_qty = {
                str(item.get("id")): int(item.get("order_qty") or 1)
                for item in self.items
                if item.get("id")
            }
            enriched: list[dict] = []
            for item in items:
                item_id = str(item.get("id") or "")
                stock = int(item.get("stock_quantity") or 0)
                qty = prior_qty.get(item_id, 1)
                if stock > 0:
                    qty = max(1, min(qty, stock))
                else:
                    qty = 1
                enriched.append({**item, "order_qty": qty})
            self.items = enriched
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
    def set_category_filter(self, value: str):
        self.category_filter = value or "All"

    @rx.event
    def set_search_query(self, value: str):
        self.search_query = value

    @rx.event
    def bump_order_qty(self, item_id: str, delta: int):
        """Adjust the quantity a User will add to cart for one product card."""
        updated: list[dict] = []
        for item in self.items:
            if item.get("id") != item_id:
                updated.append(item)
                continue
            stock = int(item.get("stock_quantity") or 0)
            current = int(item.get("order_qty") or 1)
            ceiling = max(1, stock) if stock > 0 else 1
            new_qty = max(1, min(ceiling, current + int(delta)))
            updated.append({**item, "order_qty": new_qty})
        self.items = updated

    def reset_order_qty(self, item_id: str) -> None:
        """Reset a product card qty picker after a successful add-to-cart."""
        updated: list[dict] = []
        for item in self.items:
            if item.get("id") == item_id:
                updated.append({**item, "order_qty": 1})
            else:
                updated.append(item)
        self.items = updated

    @rx.event
    def open_create(self):
        self.form_mode = "create"
        self.editing_id = ""
        self.form_name = ""
        self.form_category = DEPARTMENTS[0]
        self.form_description = ""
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
        self.form_description = str(match.get("description") or "")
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
    def set_form_description(self, value: str):
        self.form_description = value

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
        description = self.form_description.strip()
        price = _parse_price(self.form_price)
        qty = _parse_qty(self.form_stock)
        tag = self.form_stock_tag if self.form_stock_tag in store.STOCK_TAGS else "auto"

        if not name:
            self.form_error = "Item name is required."
            return
        if not category:
            self.form_error = "Department / category is required."
            return
        if not description:
            self.form_error = "Store description is required."
            return
        if price is None:
            self.form_error = "Enter a valid PHP price (0 or greater)."
            return
        if qty is None:
            self.form_error = "Enter a valid stock quantity (0 or greater)."
            return

        payload = {
            "name": name,
            "category": category,
            "description": description,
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
