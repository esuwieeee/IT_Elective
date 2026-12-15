"""App entry: routes only. UI lives in components/; logic in *state.py."""

from __future__ import annotations

import reflex as rx

from reflex_app.admin_sync_state import AdminSyncState
from reflex_app.auth import AuthState
from reflex_app.cart_state import CartState
from reflex_app.components.admin_view import admin_inventory_view
from reflex_app.components.layout import login_view
from reflex_app.components.storefront_view import (
    user_history_view,
    user_storefront_view,
)
from reflex_app.inventory_state import InventoryState
from reflex_app.theme import GLOBAL_STYLE, STYLESHEETS


def index() -> rx.Component:
    return rx.center(
        rx.text("Redirecting…", color="#635d58"),
        min_height="100vh",
        background="#f9f9fc",
    )


app = rx.App(
    stylesheets=STYLESHEETS,
    style=GLOBAL_STYLE,
)
app.add_page(
    index,
    route="/",
    title="Opus & Pearl · Sign in",
    on_load=AuthState.redirect_from_index,
)
app.add_page(
    login_view,
    route="/login",
    title="Opus & Pearl · Enter the Chamber",
    on_load=AuthState.redirect_if_logged_in,
)
app.add_page(
    admin_inventory_view,
    route="/admin",
    title="Opus & Pearl · Atelier Desk",
    on_load=[
        AuthState.require_admin,
        InventoryState.load_admin_inventory,
        AdminSyncState.load_orders,
        AdminSyncState.run_live_sync,
    ],
)
app.add_page(
    user_storefront_view,
    route="/user",
    title="Opus & Pearl · Chamber Collection",
    on_load=[
        AuthState.require_user,
        InventoryState.load_storefront,
        CartState.load_user_session_data,
        CartState.run_live_sync,
    ],
)
app.add_page(
    user_history_view,
    route="/user/history",
    title="Opus & Pearl · Purchase History",
    on_load=[
        AuthState.require_user,
        CartState.load_user_session_data,
        CartState.run_live_sync,
    ],
)
