"""Admin live sync: stock counts + checkout order log without resetting state."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import reflex as rx

from reflex_app.auth import AuthState
from reflex_app import inventory_store as inventory
from reflex_app import order_store


class AdminSyncState(rx.State):
    """Polling state for the Admin dashboard (separate from form/CRUD state)."""

    orders: list[dict[str, Any]] = []
    sync_note: str = "Waiting for first sync…"
    last_synced_label: str = ""
    live_update_flash: bool = False
    order_count: int = 0
    last_inventory_fp: str = ""
    last_orders_fp: str = ""

    @rx.event
    async def load_orders(self):
        auth = await self.get_state(AuthState)
        session = auth.verified_session()
        if not session or session.get("role") != "admin":
            return rx.redirect("/login")
        self.orders = order_store.list_orders(limit=50)
        self.order_count = len(self.orders)
        self.last_orders_fp = order_store.orders_fingerprint()
        self.last_synced_label = datetime.now().strftime("%H:%M:%S")
        self.sync_note = "Order log loaded."

    @rx.event
    async def poll_admin_sync(self):
        """Silent refresh of inventory + orders while Admin stays on the page."""
        auth = await self.get_state(AuthState)
        session = auth.verified_session()
        if not session or session.get("role") != "admin":
            return

        # Pull latest inventory into InventoryState without toggling its loading spinner.
        from reflex_app.inventory_state import InventoryState

        inv_state = await self.get_state(InventoryState)
        try:
            items, backend = await inventory.list_items(include_archived=True)
            if not inv_state.show_archived:
                items = [item for item in items if not item["archived"]]
            inv_fp = "|".join(
                f"{item['id']}:{item['stock_quantity']}:{item['archived']}"
                for item in items
            )
            orders = order_store.list_orders(limit=50)
            orders_fp = order_store.orders_fingerprint()

            changed = inv_fp != self.last_inventory_fp or orders_fp != self.last_orders_fp
            if self.last_inventory_fp and changed:
                self.live_update_flash = True
                self.sync_note = "Live update — stock or new checkout detected."
            else:
                self.live_update_flash = False
                self.sync_note = "Synced with inventory & checkout log."

            inv_state.items = items
            inv_state.backend_label = backend
            inv_state.error = ""

            self.orders = orders
            self.order_count = len(orders)
            self.last_inventory_fp = inv_fp
            self.last_orders_fp = orders_fp
            self.last_synced_label = datetime.now().strftime("%H:%M:%S")
        except Exception as error:  # noqa: BLE001
            self.sync_note = f"Sync paused: {error}"
            self.live_update_flash = False
