"""App entry: routes only. UI lives in components/; logic in *state.py."""

from __future__ import annotations

import reflex as rx

from reflex_app.admin_sync_state import AdminSyncState
from reflex_app.auth import AuthState
from reflex_app.components.admin_view import admin_inventory_view
from reflex_app.components.layout import login_view
from reflex_app.components.storefront_view import user_storefront_view
from reflex_app.inventory_state import InventoryState


def index() -> rx.Component:
    return rx.center(
        rx.text("Redirecting…", color=rx.color("gray", 11)),
        min_height="100vh",
    )


app = rx.App()
app.add_page(
    index,
    route="/",
    title="Inventory · Sign in",
    on_load=AuthState.redirect_from_index,
)
app.add_page(
    login_view,
    route="/login",
    title="Sign in · Admin or User",
    on_load=AuthState.redirect_if_logged_in,
)
app.add_page(
    admin_inventory_view,
    route="/admin",
    title="Admin · Inventory",
    on_load=[
        AuthState.require_admin,
        InventoryState.load_admin_inventory,
        AdminSyncState.load_orders,
        AdminSyncState.poll_admin_sync,
    ],
)
app.add_page(
    user_storefront_view,
    route="/user",
    title="Storefront & Cart",
    on_load=[AuthState.require_user, InventoryState.load_storefront],
)
