"""Admin inventory UI — Opus & Pearl atelier chrome."""

from __future__ import annotations

from typing import Any

import reflex as rx

from reflex_app.admin_sync_state import AdminSyncState
from reflex_app.components.badges import stock_badge
from reflex_app.components.layout import app_shell
from reflex_app.inventory_state import InventoryState
from reflex_app.inventory_store import LOW_STOCK_THRESHOLD
from reflex_app.theme import (
    ADMIN_ACCENT,
    ADMIN_BORDER,
    ADMIN_INK,
    ADMIN_MUTED,
    ADMIN_PANEL,
    ADMIN_ROW,
    FONT_DISPLAY,
    INVERSE_SURFACE,
    SHADOW_SOFT,
)


def _label(text: str) -> rx.Component:
    return rx.text(
        text,
        font_size="0.7rem",
        font_weight="700",
        letter_spacing="0.08em",
        text_transform="uppercase",
        color=ADMIN_MUTED,
    )


def _form_dialog() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                rx.cond(
                    InventoryState.form_mode == "create",
                    "Add instrument",
                    "Edit instrument",
                ),
                font_family=FONT_DISPLAY,
            ),
            rx.dialog.description(
                "Name, department, store description, PHP price, stock, and tag.",
                size="2",
                margin_bottom="3",
                color=ADMIN_MUTED,
            ),
            rx.vstack(
                _label("Item name"),
                rx.input(
                    value=InventoryState.form_name,
                    on_change=InventoryState.set_form_name,
                    placeholder="e.g. Cutaway Acoustic-Electric Guitar",
                    width="100%",
                    style={"color": ADMIN_INK, "caret_color": ADMIN_INK},
                ),
                _label("Department"),
                rx.select.root(
                    rx.select.trigger(placeholder="Department", width="100%"),
                    rx.select.content(
                        rx.foreach(
                            InventoryState.departments,
                            lambda dept: rx.select.item(dept, value=dept),
                        ),
                    ),
                    value=InventoryState.form_category,
                    on_change=InventoryState.set_form_category,
                    width="100%",
                ),
                _label("Store description"),
                rx.text_area(
                    value=InventoryState.form_description,
                    on_change=InventoryState.set_form_description,
                    placeholder="Storefront copy for shoppers…",
                    width="100%",
                    rows="3",
                    style={"color": ADMIN_INK, "caret_color": ADMIN_INK},
                ),
                rx.hstack(
                    rx.vstack(
                        _label("Price"),
                        rx.input(
                            value=InventoryState.form_price,
                            on_change=InventoryState.set_form_price,
                            placeholder="₱0.00",
                            width="100%",
                            style={"color": ADMIN_INK, "caret_color": ADMIN_INK},
                        ),
                        width="50%",
                        spacing="1",
                    ),
                    rx.vstack(
                        _label("Stock quantity"),
                        rx.input(
                            value=InventoryState.form_stock,
                            on_change=InventoryState.set_form_stock,
                            placeholder="0",
                            width="100%",
                            style={"color": ADMIN_INK, "caret_color": ADMIN_INK},
                        ),
                        width="50%",
                        spacing="1",
                    ),
                    width="100%",
                    spacing="3",
                ),
                _label("Stock status tag"),
                rx.select.root(
                    rx.select.trigger(placeholder="Stock tag", width="100%"),
                    rx.select.content(
                        rx.select.item("Auto (from quantity)", value="auto"),
                        rx.select.item("In Stock", value="normal"),
                        rx.select.item("Low Stock", value="low_stock"),
                        rx.select.item("Out of Stock", value="out_of_stock"),
                    ),
                    value=InventoryState.form_stock_tag,
                    on_change=InventoryState.set_form_stock_tag,
                    width="100%",
                ),
                rx.text(
                    f"Auto: Out of Stock at 0, Low Stock ≤ {LOW_STOCK_THRESHOLD}, "
                    "otherwise In Stock.",
                    size="1",
                    color=ADMIN_MUTED,
                ),
                rx.cond(
                    InventoryState.form_error != "",
                    rx.callout(
                        InventoryState.form_error,
                        icon="triangle_alert",
                        color_scheme="red",
                        size="1",
                        width="100%",
                    ),
                ),
                spacing="2",
                width="100%",
                padding_y="2",
            ),
            rx.hstack(
                rx.dialog.close(
                    rx.button(
                        "Cancel",
                        variant="solid",
                        high_contrast=True,
                        color_scheme="gray",
                    ),
                ),
                rx.button(
                    "Save",
                    on_click=InventoryState.save_form,
                    style={
                        "background": INVERSE_SURFACE,
                        "color": "#ffffff",
                        "text_transform": "uppercase",
                        "letter_spacing": "0.08em",
                        "font_size": "0.7rem",
                        "font_weight": "700",
                    },
                ),
                spacing="3",
                justify="end",
                width="100%",
                margin_top="3",
            ),
            max_width="28rem",
            style={"background": ADMIN_ROW, "color": ADMIN_INK},
            class_name="admin-desk",
        ),
        open=InventoryState.form_open,
        on_open_change=lambda open: rx.cond(
            open,
            rx.console_log(""),
            InventoryState.close_form,
        ),
    )


def _item_row(item: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.vstack(
                rx.text(
                    item["name"],
                    font_family=FONT_DISPLAY,
                    font_weight="600",
                    font_size="1.05rem",
                    color=ADMIN_INK,
                ),
                rx.text(
                    item["category"],
                    size="1",
                    color=ADMIN_ACCENT,
                    font_weight="700",
                    letter_spacing="0.06em",
                    text_transform="uppercase",
                ),
                rx.text(item["description"], size="1", color=ADMIN_MUTED),
                spacing="1",
                align="start",
                max_width="28rem",
            )
        ),
        rx.table.cell(
            rx.text(item["price_label"], font_weight="700", color=ADMIN_INK)
        ),
        rx.table.cell(
            rx.text(item["stock_quantity"], font_weight="600", color=ADMIN_INK)
        ),
        rx.table.cell(
            rx.vstack(
                stock_badge(item, solid=True),
                rx.select.root(
                    rx.select.trigger(placeholder="Tag", size="1"),
                    rx.select.content(
                        rx.select.item("Auto", value="auto"),
                        rx.select.item("In Stock", value="normal"),
                        rx.select.item("Low Stock", value="low_stock"),
                        rx.select.item("Out of Stock", value="out_of_stock"),
                    ),
                    value=item["stock_tag"],
                    on_change=lambda tag: InventoryState.set_item_tag(item["id"], tag),
                    size="1",
                ),
                spacing="2",
                align="start",
            )
        ),
        rx.table.cell(
            rx.cond(
                item["archived"],
                rx.badge(
                    "Archived",
                    color_scheme="gray",
                    variant="solid",
                    high_contrast=True,
                ),
                rx.badge(
                    "Active",
                    color_scheme="grass",
                    variant="solid",
                    high_contrast=True,
                ),
            )
        ),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    "Edit",
                    size="1",
                    variant="solid",
                    high_contrast=True,
                    on_click=lambda: InventoryState.open_edit(item["id"]),
                    style={"background": INVERSE_SURFACE, "color": "#f5f5f5"},
                ),
                rx.cond(
                    item["archived"],
                    rx.button(
                        "Restore",
                        size="1",
                        variant="solid",
                        color_scheme="green",
                        high_contrast=True,
                        on_click=lambda: InventoryState.restore_item(item["id"]),
                    ),
                    rx.button(
                        "Archive",
                        size="1",
                        variant="solid",
                        color_scheme="amber",
                        high_contrast=True,
                        on_click=lambda: InventoryState.archive_item(item["id"]),
                    ),
                ),
                rx.button(
                    "Delete",
                    size="1",
                    variant="solid",
                    color_scheme="red",
                    high_contrast=True,
                    on_click=lambda: InventoryState.delete_item(item["id"]),
                ),
                spacing="2",
                wrap="wrap",
            )
        ),
        align="center",
    )


def _order_row(order: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.code(order["short_id"], color_scheme="gray", high_contrast=True)),
        rx.table.cell(rx.text(order["created_label"], size="2", color=ADMIN_INK)),
        rx.table.cell(rx.text(order["user_email"], size="2", color=ADMIN_INK)),
        rx.table.cell(rx.text(order["summary"], size="2", color=ADMIN_MUTED)),
        rx.table.cell(
            rx.text(order["total_label"], weight="bold", color=ADMIN_INK)
        ),
        rx.table.cell(
            rx.badge(
                order["item_count"],
                variant="solid",
                high_contrast=True,
                color_scheme="gray",
            )
        ),
        align="center",
    )


def _live_sync_banner() -> rx.Component:
    return rx.hstack(
        rx.cond(
            AdminSyncState.live_update_flash,
            rx.badge(
                "Live update",
                variant="solid",
                high_contrast=True,
                style={"background": ADMIN_ACCENT, "color": "#fff8e0"},
            ),
            rx.badge(
                "Auto-sync",
                variant="solid",
                high_contrast=True,
                style={"background": INVERSE_SURFACE, "color": "#f5f5f5"},
            ),
        ),
        rx.text(AdminSyncState.sync_note, size="2", color=ADMIN_INK, font_weight="500"),
        rx.spacer(),
        rx.text(
            "Last sync ",
            AdminSyncState.last_synced_label,
            size="1",
            color=ADMIN_MUTED,
            font_weight="600",
        ),
        rx.moment(
            interval=3000,
            on_change=AdminSyncState.poll_admin_sync,
            display="none",
        ),
        width="100%",
        align="center",
        padding="0.85rem 1.15rem",
        border_radius="0.75rem",
        background=ADMIN_PANEL,
        box_shadow=SHADOW_SOFT,
        border=f"1px solid {ADMIN_BORDER}",
    )


def _metric(label: str, value: Any) -> rx.Component:
    return rx.vstack(
        rx.text(
            label,
            font_size="0.65rem",
            font_weight="700",
            letter_spacing="0.12em",
            text_transform="uppercase",
            color=ADMIN_MUTED,
        ),
        rx.text(
            value,
            font_family=FONT_DISPLAY,
            font_size="1.65rem",
            font_weight="600",
            color=ADMIN_INK,
            line_height="1.2",
        ),
        spacing="1",
        align="start",
        flex="1",
        min_width="8rem",
        padding="0.9rem 1rem",
        border_radius="0.5rem",
        background=ADMIN_ROW,
        border=f"1px solid {ADMIN_BORDER}",
    )


def _inventory_filters() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.box(
                rx.hstack(
                    rx.icon("search", size=16, color=ADMIN_MUTED),
                    rx.input(
                        placeholder="Search inventory…",
                        value=InventoryState.admin_search,
                        on_change=InventoryState.set_admin_search,
                        width="100%",
                        class_name="login-field",
                        style={
                            "color": ADMIN_INK,
                            "caret_color": ADMIN_INK,
                            "background": ADMIN_ROW,
                            "border_color": ADMIN_BORDER,
                        },
                    ),
                    width="100%",
                    align="center",
                    spacing="2",
                ),
                width="100%",
                flex="2",
                class_name="login-field",
            ),
            rx.select.root(
                rx.select.trigger(placeholder="Department", width="100%"),
                rx.select.content(
                    rx.select.item("All departments", value="All"),
                    rx.foreach(
                        InventoryState.departments,
                        lambda dept: rx.select.item(dept, value=dept),
                    ),
                ),
                value=InventoryState.admin_department,
                on_change=InventoryState.set_admin_department,
                size="2",
                width="100%",
                flex="1",
                min_width="10rem",
            ),
            rx.select.root(
                rx.select.trigger(placeholder="Stock", width="100%"),
                rx.select.content(
                    rx.select.item("All stock", value="All"),
                    rx.select.item("In Stock", value="normal"),
                    rx.select.item("Low Stock", value="low_stock"),
                    rx.select.item("Out of Stock", value="out_of_stock"),
                ),
                value=InventoryState.admin_stock_filter,
                on_change=InventoryState.set_admin_stock_filter,
                size="2",
                width="100%",
                flex="1",
                min_width="9rem",
            ),
            rx.select.root(
                rx.select.trigger(placeholder="Status", width="100%"),
                rx.select.content(
                    rx.select.item("All status", value="All"),
                    rx.select.item("Active", value="active"),
                    rx.select.item("Archived", value="archived"),
                ),
                value=InventoryState.admin_status_filter,
                on_change=InventoryState.set_admin_status_filter,
                size="2",
                width="100%",
                flex="1",
                min_width="8rem",
            ),
            rx.button(
                "Clear",
                on_click=InventoryState.clear_admin_filters,
                variant="outline",
                high_contrast=True,
                size="2",
                style={"color": ADMIN_INK, "border_color": ADMIN_BORDER},
            ),
            width="100%",
            align="center",
            spacing="3",
            wrap="wrap",
        ),
        rx.text(
            "Showing ",
            InventoryState.admin_visible_count,
            " of ",
            InventoryState.items.length(),
            " products",
            size="2",
            color=ADMIN_MUTED,
            font_weight="600",
        ),
        spacing="2",
        width="100%",
        align="start",
    )


def _checkout_log() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.vstack(
                rx.text(
                    "Orders desk",
                    font_size="0.7rem",
                    font_weight="700",
                    letter_spacing="0.14em",
                    text_transform="uppercase",
                    color=ADMIN_ACCENT,
                ),
                rx.heading(
                    "Orders & revenue",
                    font_family=FONT_DISPLAY,
                    font_size="1.5rem",
                    font_weight="600",
                    color=ADMIN_INK,
                ),
                spacing="1",
                align="start",
            ),
            rx.spacer(),
            rx.badge(
                rx.fragment(AdminSyncState.desk_order_count, " orders"),
                variant="solid",
                high_contrast=True,
                style={"background": ADMIN_ACCENT, "color": "#fff8e0"},
            ),
            width="100%",
            align="center",
        ),
        rx.text(
            "Updates automatically every few seconds when shoppers check out.",
            size="2",
            color=ADMIN_MUTED,
        ),
        rx.flex(
            _metric("Total orders", AdminSyncState.desk_order_count),
            _metric("Units sold", AdminSyncState.desk_units_sold),
            _metric("Revenue", AdminSyncState.desk_revenue_label),
            width="100%",
            spacing="3",
            wrap="wrap",
        ),
        rx.hstack(
            rx.box(
                rx.hstack(
                    rx.icon("search", size=16, color=ADMIN_MUTED),
                    rx.input(
                        placeholder="Search orders by id, user, item…",
                        value=AdminSyncState.order_search,
                        on_change=AdminSyncState.set_order_search,
                        width="100%",
                        class_name="login-field",
                        style={
                            "color": ADMIN_INK,
                            "caret_color": ADMIN_INK,
                            "background": ADMIN_ROW,
                            "border_color": ADMIN_BORDER,
                        },
                    ),
                    width="100%",
                    align="center",
                    spacing="2",
                ),
                width="100%",
                class_name="login-field",
            ),
            rx.text(
                AdminSyncState.visible_order_count,
                " shown",
                size="2",
                color=ADMIN_MUTED,
                font_weight="600",
                white_space="nowrap",
            ),
            width="100%",
            align="center",
            spacing="3",
        ),
        rx.cond(
            AdminSyncState.orders.length() == 0,
            rx.callout(
                "No checkouts yet. When a User completes checkout, the order shows here.",
                icon="info",
                color_scheme="gray",
                high_contrast=True,
                width="100%",
            ),
            rx.cond(
                AdminSyncState.visible_order_count == 0,
                rx.callout(
                    "No orders match this search.",
                    icon="info",
                    color_scheme="gray",
                    high_contrast=True,
                    width="100%",
                ),
                rx.box(
                    rx.table.root(
                        rx.table.header(
                            rx.table.row(
                                rx.table.column_header_cell("Order"),
                                rx.table.column_header_cell("When"),
                                rx.table.column_header_cell("User"),
                                rx.table.column_header_cell("Items"),
                                rx.table.column_header_cell("Total"),
                                rx.table.column_header_cell("Qty"),
                            )
                        ),
                        rx.table.body(
                            rx.foreach(AdminSyncState.visible_orders, _order_row)
                        ),
                        width="100%",
                        variant="surface",
                        size="2",
                    ),
                    width="100%",
                    overflow_x="auto",
                    border_radius="0.75rem",
                    background=ADMIN_ROW,
                    box_shadow=SHADOW_SOFT,
                    border=f"1px solid {ADMIN_BORDER}",
                    padding="0.5rem",
                ),
            ),
        ),
        spacing="3",
        width="100%",
        align="start",
        padding_top="2",
    )


def admin_inventory_view() -> rx.Component:
    return rx.fragment(
        app_shell(
            rx.box(
                rx.vstack(
                    rx.hstack(
                        rx.vstack(
                            rx.text(
                                "Atelier Desk",
                                font_size="0.7rem",
                                font_weight="700",
                                letter_spacing="0.16em",
                                text_transform="uppercase",
                                color=ADMIN_ACCENT,
                            ),
                            rx.heading(
                                "Inventory management",
                                font_family=FONT_DISPLAY,
                                font_size=["2rem", "2.5rem"],
                                font_weight="600",
                                color=ADMIN_INK,
                            ),
                            rx.text(
                                "Create, edit, archive, and tag stock. "
                                "Checkout deductions sync live into this dashboard.",
                                color=ADMIN_MUTED,
                            ),
                            align="start",
                            spacing="2",
                        ),
                        rx.spacer(),
                        rx.button(
                            "Add product",
                            on_click=InventoryState.open_create,
                            style={
                                "background": INVERSE_SURFACE,
                                "color": "#ffffff",
                                "text_transform": "uppercase",
                                "letter_spacing": "0.1em",
                                "font_size": "0.7rem",
                                "font_weight": "700",
                                "border_radius": "0.25rem",
                                "height": "2.75rem",
                            },
                        ),
                        width="100%",
                        align="center",
                        wrap="wrap",
                        spacing="3",
                    ),
                    _live_sync_banner(),
                    # Orders & revenue first — visible without scrolling past 140 inventory rows.
                    _checkout_log(),
                    rx.divider(border_color=ADMIN_BORDER),
                    rx.hstack(
                        rx.vstack(
                            rx.text(
                                "Inventory desk",
                                font_size="0.7rem",
                                font_weight="700",
                                letter_spacing="0.14em",
                                text_transform="uppercase",
                                color=ADMIN_ACCENT,
                            ),
                            rx.heading(
                                "Stock catalog",
                                font_family=FONT_DISPLAY,
                                font_size="1.5rem",
                                font_weight="600",
                                color=ADMIN_INK,
                            ),
                            spacing="1",
                            align="start",
                        ),
                        rx.spacer(),
                        rx.cond(
                            InventoryState.backend_label != "",
                            rx.text(
                                "Storage: ",
                                InventoryState.backend_label,
                                size="2",
                                color=ADMIN_INK,
                                font_weight="600",
                            ),
                        ),
                        width="100%",
                        align="center",
                    ),
                    rx.cond(
                        InventoryState.error != "",
                        rx.callout(
                            InventoryState.error,
                            icon="triangle_alert",
                            color_scheme="red",
                            high_contrast=True,
                            width="100%",
                        ),
                    ),
                    rx.cond(
                        InventoryState.success != "",
                        rx.callout(
                            InventoryState.success,
                            icon="check",
                            color_scheme="green",
                            high_contrast=True,
                            width="100%",
                        ),
                    ),
                    rx.hstack(
                        rx.button(
                            rx.cond(
                                InventoryState.show_archived,
                                "Showing archived",
                                "Hiding archived",
                            ),
                            on_click=InventoryState.toggle_show_archived,
                            variant="solid",
                            high_contrast=True,
                            color_scheme="gray",
                            size="2",
                        ),
                        rx.button(
                            "Refresh now",
                            on_click=[
                                InventoryState.load_admin_inventory,
                                AdminSyncState.load_orders,
                                AdminSyncState.poll_admin_sync,
                            ],
                            variant="outline",
                            high_contrast=True,
                            size="2",
                            style={"color": ADMIN_INK, "border_color": ADMIN_BORDER},
                        ),
                        spacing="3",
                    ),
                    _inventory_filters(),
                    rx.cond(
                        InventoryState.loading,
                        rx.text(
                            "Loading inventory…",
                            color=ADMIN_MUTED,
                            font_weight="600",
                        ),
                        rx.cond(
                            InventoryState.items.length() == 0,
                            rx.text(
                                "No products yet. Click Add product to create one.",
                                color=ADMIN_MUTED,
                            ),
                            rx.cond(
                                InventoryState.admin_visible_count == 0,
                                rx.callout(
                                    "No products match this search or filter.",
                                    icon="info",
                                    color_scheme="gray",
                                    high_contrast=True,
                                    width="100%",
                                ),
                                rx.box(
                                    rx.table.root(
                                        rx.table.header(
                                            rx.table.row(
                                                rx.table.column_header_cell("Item"),
                                                rx.table.column_header_cell("Price"),
                                                rx.table.column_header_cell("Stock"),
                                                rx.table.column_header_cell("Stock tag"),
                                                rx.table.column_header_cell("Status"),
                                                rx.table.column_header_cell("Actions"),
                                            )
                                        ),
                                        rx.table.body(
                                            rx.foreach(
                                                InventoryState.admin_visible_items,
                                                _item_row,
                                            ),
                                        ),
                                        width="100%",
                                        variant="surface",
                                    ),
                                    width="100%",
                                    overflow_x="auto",
                                    border_radius="0.75rem",
                                    background=ADMIN_ROW,
                                    box_shadow=SHADOW_SOFT,
                                    border=f"1px solid {ADMIN_BORDER}",
                                    padding="0.5rem",
                                ),
                            ),
                        ),
                    ),
                    spacing="4",
                    width="100%",
                    align="start",
                ),
                class_name="admin-desk",
                width="100%",
                background=ADMIN_PANEL,
                border_radius="1rem",
                padding=["1rem", "1.25rem", "1.5rem"],
                border=f"1px solid {ADMIN_BORDER}",
            ),
            title="Admin",
            wide=True,
        ),
        _form_dialog(),
    )
