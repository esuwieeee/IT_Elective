"""Reflex state for Admin inventory CRUD and User storefront."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

import reflex as rx

from reflex_app.auth import AuthState
from reflex_app.currency import parse_money
from reflex_app import inventory_store as store
from reflex_app.inventory_store import DEPARTMENTS

_SAFE_NAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")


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
    # Storefront grid — kept as a base var so search/category updates always refresh UI.
    catalog_items: list[dict] = []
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
    admin_stock_filter: str = "All"  # All | normal | low_stock | overstock | out_of_stock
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
    form_image_url: str = ""
    form_error: str = ""
    form_saving: bool = False
    form_uploading: bool = False

    def recompute_catalog(self) -> None:
        """Refresh storefront cards from items + search + department filters."""
        query = str(self.search_query or "").strip().lower()
        tokens = [tok for tok in query.replace(",", " ").split() if tok]
        selected = str(self.category_filter or "All")
        results: list[dict] = []
        for item in self.items:
            if selected not in ("", "All") and item.get("category") != selected:
                continue
            if tokens:
                hay = (
                    f"{item.get('name', '')} {item.get('category', '')} "
                    f"{item.get('description', '')} {item.get('tag_label', '')}"
                ).lower()
                if not all(tok in hay for tok in tokens):
                    continue
            results.append(item)
        self.catalog_items = results

    @rx.var(cache=True)
    def visible_items(self) -> list[dict]:
        """Storefront cards (mirrors catalog_items for existing bindings)."""
        return list(self.catalog_items)

    @rx.var(cache=True)
    def visible_count(self) -> int:
        return len(self.catalog_items)

    @rx.var(cache=True)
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
                # Include qty / price so typing numbers (e.g. stock "12" or "4950") matches.
                price_raw = str(item.get("price") or "")
                price_label = str(item.get("price_label") or "").replace(",", "")
                stock_raw = str(item.get("stock_quantity") or "")
                hay = (
                    f"{item.get('name', '')} {item.get('category', '')} "
                    f"{item.get('description', '')} {stock_raw} {price_raw} "
                    f"{price_label} {item.get('tag_label', '')} {item.get('id', '')}"
                ).lower()
                # Also allow digit-only queries without currency/punctuation noise.
                hay_digits = "".join(ch for ch in hay if ch.isdigit() or ch.isspace())
                q_compact = query.replace(",", "").replace("₱", "").strip()
                if query not in hay and q_compact not in hay and q_compact not in hay_digits:
                    continue
            results.append(item)
        return results

    @rx.var(cache=True)
    def admin_visible_count(self) -> int:
        return len(self.admin_visible_items)

    @rx.event(debounce=250)
    def set_admin_search(self, value: str):
        # Debounced so rapid typing does not recompute the admin table every keystroke.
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
            self.recompute_catalog()
        except Exception as error:  # noqa: BLE001
            self.error = f"Could not load inventory: {error}"
            self.items = []
            self.catalog_items = []
        self.loading = False

    @rx.event
    def toggle_show_archived(self):
        self.show_archived = not self.show_archived
        return InventoryState.load_admin_inventory

    @rx.event
    def set_category_filter(self, value: str):
        self.category_filter = value or "All"
        self.recompute_catalog()

    @rx.event
    def set_search_query(self, value: str):
        self.search_query = value
        self.recompute_catalog()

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
        self.recompute_catalog()

    def reset_order_qty(self, item_id: str) -> None:
        """Reset a product card qty picker after a successful add-to-cart."""
        updated: list[dict] = []
        for item in self.items:
            if item.get("id") == item_id:
                updated.append({**item, "order_qty": 1})
            else:
                updated.append(item)
        self.items = updated
        self.recompute_catalog()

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
        self.form_image_url = ""
        self.form_error = ""
        self.form_saving = False
        self.form_uploading = False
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
        self.form_image_url = str(match.get("custom_image") or "")
        self.form_error = ""
        self.form_saving = False
        self.form_uploading = False
        self.form_open = True
        self.success = ""

    @rx.event
    def close_form(self):
        self.form_open = False
        self.form_error = ""
        self.form_saving = False
        self.form_uploading = False

    @rx.event
    def set_form_open(self, is_open: bool):
        self.form_open = bool(is_open)
        if not is_open:
            self.form_error = ""
            self.form_saving = False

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
    def set_form_image_url(self, value: str):
        self.form_image_url = value

    @rx.event
    def clear_form_image(self):
        self.form_image_url = ""

    @rx.event
    async def handle_product_image_upload(self, files: list[rx.UploadFile]):
        """Upload a product photo to Supabase Storage (fallback: local /_upload)."""
        if not files:
            self.form_error = "Choose an image file first, then click Use selected image."
            return rx.toast.warning(self.form_error)
        self.form_uploading = True
        self.form_error = ""
        try:
            upload = files[0]
            raw_name = Path(upload.name or "product.jpg").name
            safe = _SAFE_NAME_RE.sub("_", raw_name).strip("._") or "product.jpg"
            data = await upload.read()
            if not data:
                raise ValueError("Image file is empty.")

            from reflex_app.product_images import upload_product_image
            from reflex_app.supabase_client import credentials_configured

            if credentials_configured():
                self.form_image_url = await upload_product_image(
                    filename=safe,
                    data=data,
                )
            else:
                unique = f"{uuid.uuid4().hex[:10]}_{safe}"
                dest = rx.get_upload_dir() / unique
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                self.form_image_url = f"/_upload/{unique}"
        except Exception as error:  # noqa: BLE001
            self.form_error = f"Image upload failed: {error}"
            self.form_uploading = False
            return rx.toast.error(self.form_error)
        self.form_uploading = False
        return [
            rx.clear_selected_files("admin-product-image"),
            rx.toast.success("Product image attached."),
        ]

    @rx.event
    async def save_form(self):
        auth = await self.get_state(AuthState)
        verified = auth.verified_session()
        if not verified or verified.get("role") != "admin":
            return rx.redirect("/login")

        self.form_saving = True
        self.form_error = ""

        name = self.form_name.strip()
        category = self.form_category.strip()
        description = self.form_description.strip()
        price = _parse_price(self.form_price)
        qty = _parse_qty(self.form_stock)
        tag = self.form_stock_tag if self.form_stock_tag in store.STOCK_TAGS else "auto"
        custom_image = self.form_image_url.strip()

        if not name:
            self.form_error = "Item name is required."
            self.form_saving = False
            return
        if not category:
            self.form_error = "Department / category is required."
            self.form_saving = False
            return
        if not description:
            self.form_error = "Store description is required."
            self.form_saving = False
            return
        if price is None:
            self.form_error = "Enter a valid PHP price (0 or greater)."
            self.form_saving = False
            return
        if qty is None:
            self.form_error = "Enter a valid stock quantity (0 or greater)."
            self.form_saving = False
            return

        payload = {
            "name": name,
            "category": category,
            "description": description,
            "price": price,
            "stock_quantity": qty,
            "stock_tag": tag,
            "custom_image": custom_image,
        }

        try:
            if self.form_mode == "create":
                await store.create_item(payload)
                self.success = f"Added “{name}”."
            else:
                updated = await store.update_item(self.editing_id, payload)
                if not updated:
                    self.form_error = "Could not update item."
                    self.form_saving = False
                    return rx.toast.error(self.form_error)
                self.success = f"Updated “{name}”."
        except Exception as error:  # noqa: BLE001
            self.form_error = f"Save failed: {error}"
            self.form_saving = False
            return rx.toast.error(self.form_error)

        self.form_open = False
        self.form_saving = False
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
