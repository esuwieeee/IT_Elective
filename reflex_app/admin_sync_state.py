"""Admin live sync: stock counts + checkout order log without resetting state."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

import reflex as rx

from reflex_app import analytics
from reflex_app.auth import AuthState
from reflex_app.currency import format_php
from reflex_app import inventory_store as inventory
from reflex_app import order_store
from reflex_app import sync_bus

_POLL_INTERVAL_S = 1.0


class AdminSyncState(rx.State):
    """Live sync for the Admin dashboard (separate from form/CRUD state)."""

    orders: list[dict[str, Any]] = []
    sync_note: str = "Waiting for first sync…"
    last_synced_label: str = ""
    live_update_flash: bool = False
    order_count: int = 0
    units_sold: int = 0
    revenue: float = 0.0
    revenue_label: str = format_php(0)
    order_search: str = ""
    charts_loading: bool = False

    # Chart series for rx.recharts (kept as plain lists for the frontend).
    revenue_series: list[dict[str, Any]] = []
    units_by_dept: list[dict[str, Any]] = []
    stock_status_series: list[dict[str, Any]] = []
    stock_by_dept: list[dict[str, Any]] = []

    # Backend-only: change detectors + concurrency / loop generation.
    _last_inv_token: str = ""
    _last_orders_fp: str = ""
    _last_inventory_rev: int = -1
    _last_orders_rev: int = -1
    _sync_busy: bool = False
    _sync_generation: int = 0
    _hydrated: bool = False

    @rx.var(cache=True)
    def visible_orders(self) -> list[dict[str, Any]]:
        query = self.order_search.strip().lower()
        if not query:
            return self.orders
        results: list[dict[str, Any]] = []
        for order in self.orders:
            hay = (
                f"{order.get('short_id', '')} {order.get('user_email', '')} "
                f"{order.get('summary', '')} {order.get('total_label', '')}"
            ).lower()
            if query in hay:
                results.append(order)
        return results

    @rx.var(cache=True)
    def visible_order_count(self) -> int:
        return len(self.visible_orders)

    @rx.var(cache=True)
    def desk_order_count(self) -> int:
        return int(self.order_count or 0)

    @rx.var(cache=True)
    def desk_units_sold(self) -> int:
        return int(self.units_sold or 0)

    @rx.var(cache=True)
    def desk_revenue_label(self) -> str:
        """Always recompute a display label so the Admin desk stays in sync."""
        if self.revenue_label:
            return str(self.revenue_label)
        return format_php(float(self.revenue or 0))

    @rx.var(cache=True)
    def has_revenue_chart(self) -> bool:
        return len(self.revenue_series) > 0

    @rx.var(cache=True)
    def has_units_chart(self) -> bool:
        return any(int(row.get("units") or 0) > 0 for row in self.units_by_dept)

    @rx.var(cache=True)
    def has_stock_status_chart(self) -> bool:
        return any(int(row.get("count") or 0) > 0 for row in self.stock_status_series)

    @rx.var(cache=True)
    def has_stock_dept_chart(self) -> bool:
        return any(int(row.get("stock") or 0) > 0 for row in self.stock_by_dept)

    @rx.var(cache=True)
    def has_any_chart(self) -> bool:
        return (
            self.has_revenue_chart
            or self.has_units_chart
            or self.has_stock_status_chart
            or self.has_stock_dept_chart
        )

    def _apply_stats(self, stats: dict[str, Any]) -> None:
        self.order_count = int(stats.get("order_count") or 0)
        self.units_sold = int(stats.get("units_sold") or 0)
        self.revenue = float(stats.get("revenue") or 0)
        self.revenue_label = str(stats.get("revenue_label") or format_php(self.revenue))

    def _apply_charts(
        self,
        orders: list[dict[str, Any]],
        items: list[dict[str, Any]] | None,
    ) -> None:
        self.revenue_series = analytics.revenue_by_day(orders)
        self.units_by_dept = analytics.units_by_department(orders, items)
        if items is not None:
            self.stock_status_series = analytics.stock_status_breakdown(items)
            self.stock_by_dept = analytics.stock_by_department(items)

    @rx.event(debounce=250)
    def set_order_search(self, value: str):
        self.order_search = value

    @rx.event
    async def load_orders(self):
        auth = await self.get_state(AuthState)
        session = auth.verified_session()
        if not session or session.get("role") != "admin":
            return rx.redirect("/login")

        from reflex_app.inventory_state import InventoryState

        self.charts_loading = True
        orders = await order_store.list_orders(limit=200)
        self.orders = orders
        self._apply_stats(await order_store.summarize_orders())
        self._last_orders_fp = await order_store.orders_fingerprint_async()
        self._last_orders_rev = sync_bus.orders_revision()
        self._last_inv_token = await inventory.inventory_change_token()
        self._last_inventory_rev = sync_bus.inventory_revision()
        inv_state = await self.get_state(InventoryState)
        self._apply_charts(orders, list(inv_state.items or []))
        self.last_synced_label = datetime.now().strftime("%H:%M:%S")
        self.sync_note = f"Order log loaded ({order_store.backend_label()})."
        self.charts_loading = False
        self._hydrated = True

    @rx.event(background=True)
    async def run_live_sync(self):
        """Keep Admin stock / orders / charts fresh while the desk is open."""
        async with self:
            self._sync_generation += 1
            my_gen = self._sync_generation

        # Immediate first pass so the desk does not wait a full interval.
        await self._sync_once()
        while True:
            await asyncio.sleep(_POLL_INTERVAL_S)
            async with self:
                if self._sync_generation != my_gen:
                    return
            await self._sync_once()

    @rx.event(background=True)
    async def poll_admin_sync(self):
        """One-shot refresh (Refresh now)."""
        await self._sync_once()

    @rx.event(background=True)
    async def on_sync_tick(self, _date: str):
        """Moment ticker callback (receives the updated date string)."""
        await self._sync_once()

    async def _sync_once(self) -> None:
        """Pull latest inventory + orders when checkout or CRUD changes data."""
        from reflex_app.inventory_state import InventoryState

        async with self:
            if self._sync_busy:
                return
            self._sync_busy = True
            auth = await self.get_state(AuthState)
            session = auth.verified_session()
            if not session or session.get("role") != "admin":
                self._sync_busy = False
                return
            inv_state = await self.get_state(InventoryState)
            form_busy = bool(inv_state.form_open or inv_state.form_saving)
            show_archived = bool(inv_state.show_archived)
            prev_inv_token = self._last_inv_token
            prev_orders_fp = self._last_orders_fp
            prev_inv_rev = self._last_inventory_rev
            prev_orders_rev = self._last_orders_rev
            was_hydrated = bool(self._hydrated)
            prior_items = list(inv_state.items or [])

        inv_rev, orders_rev, _ = sync_bus.snapshot()

        try:
            inv_token = await inventory.inventory_change_token()
            orders_fp = await order_store.orders_fingerprint_async()

            inventory_changed = (
                not was_hydrated
                or prev_inv_token == ""
                or inv_token != prev_inv_token
                or (prev_inv_rev >= 0 and inv_rev != prev_inv_rev)
            )
            orders_changed = (
                not was_hydrated
                or prev_orders_fp == ""
                or orders_fp != prev_orders_fp
                or (prev_orders_rev >= 0 and orders_rev != prev_orders_rev)
            )

            items: list[dict[str, Any]] | None = None
            backend = ""
            if inventory_changed and not form_busy:
                items, backend = await inventory.list_items(include_archived=True)
                if not show_archived:
                    items = [item for item in items if not item["archived"]]
            elif inventory_changed and form_busy:
                # Stock still moves during checkout even if a product form is open.
                items, backend = await inventory.list_items(include_archived=True)
                if not show_archived:
                    items = [item for item in items if not item["archived"]]

            orders: list[dict[str, Any]] | None = None
            stats: dict[str, Any] | None = None
            if orders_changed:
                orders = await order_store.list_orders(limit=200)
                stats = await order_store.summarize_orders()
                orders_fp = await order_store.orders_fingerprint_async()

            changed = was_hydrated and (inventory_changed or orders_changed)
        except Exception as error:  # noqa: BLE001
            async with self:
                self.sync_note = f"Sync paused: {error}"
                self.live_update_flash = False
                self._sync_busy = False
            return

        async with self:
            inv_state = await self.get_state(InventoryState)
            if changed:
                self.live_update_flash = True
                self.sync_note = "Live update — stock or new checkout detected."
            elif form_busy:
                self.live_update_flash = False
                self.sync_note = "Live — order desk active while editing."
            else:
                self.live_update_flash = False
                self.sync_note = "Live — inventory & checkout log."

            chart_items = prior_items
            if items is not None:
                inv_state.items = items
                inv_state.backend_label = backend or inv_state.backend_label
                inv_state.error = ""
                chart_items = items

            self._last_inv_token = inv_token
            self._last_inventory_rev = sync_bus.inventory_revision()

            if orders is not None and stats is not None:
                self.orders = orders
                self._apply_stats(stats)
                self._apply_charts(orders, chart_items)
                self._last_orders_fp = orders_fp
                self._last_orders_rev = sync_bus.orders_revision()
            elif items is not None:
                self._apply_charts(list(self.orders or []), chart_items)

            self.last_synced_label = datetime.now().strftime("%H:%M:%S")
            self.charts_loading = False
            self._hydrated = True
            self._sync_busy = False
