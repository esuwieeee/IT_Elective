"""Admin inventory UI — Opus & Pearl atelier chrome."""

from __future__ import annotations

import reflex as rx

from reflex_app.admin_sync_state import AdminSyncState
from reflex_app.components.badges import stock_badge
from reflex_app.components.layout import app_shell
from reflex_app.inventory_state import InventoryState
from reflex_app.inventory_store import LOW_STOCK_THRESHOLD, OVERSTOCK_THRESHOLD
from reflex_app.theme import (
    FONT_DISPLAY,
    INVERSE_SURFACE,
    ON_SURFACE,
    ON_SURFACE_VARIANT,
    OUTLINE_VARIANT,
    PRIMARY,
    PRIMARY_FIXED,
    SECONDARY,
    SHADOW_SOFT,
    SURFACE_HIGH,
    SURFACE_LOW,
    SURFACE_LOWEST,
)


def _label(text: str) -> rx.Component:
    return rx.text(
        text,
        font_size="0.7rem",
        font_weight="700",
        letter_spacing="0.08em",
        text_transform="uppercase",
        color=SECONDARY,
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
                color=ON_SURFACE_VARIANT,
            ),
            rx.vstack(
                _label("Item name"),
                rx.input(
                    value=InventoryState.form_name,
                    on_change=InventoryState.set_form_name,
                    placeholder="e.g. Cutaway Acoustic-Electric Guitar",
                    width="100%",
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
                ),
                rx.hstack(
                    rx.vstack(
                        _label("Price"),
                        rx.input(
                            value=InventoryState.form_price,
                            on_change=InventoryState.set_form_price,
                            placeholder="₱0.00",
                            width="100%",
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
                        rx.select.item("Auto (from thresholds)", value="auto"),
                        rx.select.item("Low Stock", value="low_stock"),
                        rx.select.item("Overstock", value="overstock"),
                        rx.select.item("In Stock (normal)", value="normal"),
                    ),
                    value=InventoryState.form_stock_tag,
                    on_change=InventoryState.set_form_stock_tag,
                    width="100%",
                ),
                rx.text(
                    f"Auto uses Low ≤ {LOW_STOCK_THRESHOLD}, "
                    f"Overstock ≥ {OVERSTOCK_THRESHOLD}.",
                    size="1",
                    color=SECONDARY,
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
                        variant="soft",
                        style={"background": SURFACE_HIGH, "color": ON_SURFACE},
                    ),
                ),
                rx.button(
                    "Save",
                    on_click=InventoryState.save_form,
                    style={
                        "background": INVERSE_SURFACE,
                        "color": PRIMARY_FIXED,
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
            style={"background": SURFACE_LOWEST},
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
                    font_weight="500",
                    font_size="1.05rem",
                ),
                rx.text(
                    item["category"],
                    size="1",
                    color=PRIMARY,
                    font_weight="700",
                    letter_spacing="0.06em",
                    text_transform="uppercase",
                ),
                rx.text(item["description"], size="1", color=SECONDARY),
                spacing="1",
                align="start",
                max_width="28rem",
            )
        ),
        rx.table.cell(rx.text(item["price_label"], font_weight="600")),
        rx.table.cell(rx.text(item["stock_quantity"])),
        rx.table.cell(
            rx.vstack(
                stock_badge(item),
                rx.select.root(
                    rx.select.trigger(placeholder="Tag", size="1"),
                    rx.select.content(
                        rx.select.item("Auto", value="auto"),
                        rx.select.item("Low Stock", value="low_stock"),
                        rx.select.item("Overstock", value="overstock"),
                        rx.select.item("In Stock", value="normal"),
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
                rx.badge("Archived", color_scheme="gray", variant="outline"),
                rx.badge("Active", color_scheme="grass", variant="outline"),
            )
        ),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    "Edit",
                    size="1",
                    variant="soft",
                    on_click=lambda: InventoryState.open_edit(item["id"]),
                    style={"background": SURFACE_HIGH},
                ),
                rx.cond(
                    item["archived"],
                    rx.button(
                        "Restore",
                        size="1",
                        variant="soft",
                        color_scheme="green",
                        on_click=lambda: InventoryState.restore_item(item["id"]),
                    ),
                    rx.button(
                        "Archive",
                        size="1",
                        variant="soft",
                        color_scheme="amber",
                        on_click=lambda: InventoryState.archive_item(item["id"]),
                    ),
                ),
                rx.button(
                    "Delete",
                    size="1",
                    variant="soft",
                    color_scheme="red",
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
        rx.table.cell(rx.code(order["short_id"])),
        rx.table.cell(rx.text(order["created_label"], size="2")),
        rx.table.cell(rx.text(order["user_email"], size="2")),
        rx.table.cell(rx.text(order["summary"], size="2")),
        rx.table.cell(rx.text(order["total_label"], weight="bold")),
        rx.table.cell(rx.badge(order["item_count"], variant="soft")),
        align="center",
    )


def _live_sync_banner() -> rx.Component:
    return rx.hstack(
        rx.cond(
            AdminSyncState.live_update_flash,
            rx.badge(
                "Live update",
                variant="solid",
                style={"background": PRIMARY, "color": PRIMARY_FIXED},
            ),
            rx.badge(
                "Auto-sync",
                variant="soft",
                style={"background": SURFACE_HIGH, "color": ON_SURFACE_VARIANT},
            ),
        ),
        rx.text(AdminSyncState.sync_note, size="2", color=ON_SURFACE_VARIANT),
        rx.spacer(),
        rx.text(
            "Last sync ",
            AdminSyncState.last_synced_label,
            size="1",
            color=SECONDARY,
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
        background=SURFACE_LOWEST,
        box_shadow=SHADOW_SOFT,
        border=f"1px solid {OUTLINE_VARIANT}55",
    )


def _checkout_log() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.heading(
                "Checkout / order log",
                font_family=FONT_DISPLAY,
                font_size="1.5rem",
                font_weight="500",
            ),
            rx.badge(
                AdminSyncState.order_count,
                variant="soft",
                style={"background": SURFACE_LOW, "color": PRIMARY},
            ),
            spacing="2",
            align="center",
        ),
        rx.text(
            "Incoming User checkouts appear here automatically. "
            "Stock in the table above updates from the same sync.",
            size="2",
            color=ON_SURFACE_VARIANT,
        ),
        rx.cond(
            AdminSyncState.orders.length() == 0,
            rx.callout(
                "No checkouts yet. When a User completes checkout, the order shows here.",
                icon="info",
                color_scheme="gray",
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
                    rx.table.body(rx.foreach(AdminSyncState.orders, _order_row)),
                    width="100%",
                    variant="surface",
                    size="2",
                ),
                width="100%",
                overflow_x="auto",
                border_radius="0.75rem",
                background=SURFACE_LOWEST,
                box_shadow=SHADOW_SOFT,
                border=f"1px solid {OUTLINE_VARIANT}40",
                padding="0.5rem",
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
            rx.vstack(
                rx.hstack(
                    rx.vstack(
                        rx.text(
                            "Atelier Desk",
                            font_size="0.7rem",
                            font_weight="700",
                            letter_spacing="0.16em",
                            text_transform="uppercase",
                            color=PRIMARY,
                        ),
                        rx.heading(
                            "Inventory management",
                            font_family=FONT_DISPLAY,
                            font_size=["2rem", "2.5rem"],
                            font_weight="500",
                            color=ON_SURFACE,
                        ),
                        rx.text(
                            "Create, edit, archive, and tag stock. "
                            "Checkout deductions sync live into this dashboard.",
                            color=ON_SURFACE_VARIANT,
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
                            "color": PRIMARY_FIXED,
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
                rx.cond(
                    InventoryState.backend_label != "",
                    rx.text(
                        "Storage: ",
                        InventoryState.backend_label,
                        size="1",
                        color=SECONDARY,
                    ),
                ),
                rx.cond(
                    InventoryState.error != "",
                    rx.callout(
                        InventoryState.error,
                        icon="triangle_alert",
                        color_scheme="red",
                        width="100%",
                    ),
                ),
                rx.cond(
                    InventoryState.success != "",
                    rx.callout(
                        InventoryState.success,
                        icon="check",
                        color_scheme="green",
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
                        variant="soft",
                        size="2",
                        style={"background": SURFACE_HIGH},
                    ),
                    rx.button(
                        "Refresh now",
                        on_click=[
                            InventoryState.load_admin_inventory,
                            AdminSyncState.load_orders,
                            AdminSyncState.poll_admin_sync,
                        ],
                        variant="ghost",
                        size="2",
                    ),
                    spacing="3",
                ),
                rx.cond(
                    InventoryState.loading,
                    rx.text("Loading inventory…", color=SECONDARY),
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
                                rx.foreach(InventoryState.items, _item_row),
                            ),
                            width="100%",
                            variant="surface",
                        ),
                        width="100%",
                        overflow_x="auto",
                        border_radius="0.75rem",
                        background=SURFACE_LOWEST,
                        box_shadow=SHADOW_SOFT,
                        border=f"1px solid {OUTLINE_VARIANT}40",
                        padding="0.5rem",
                    ),
                ),
                rx.cond(
                    InventoryState.loading,
                    rx.fragment(),
                    rx.cond(
                        InventoryState.items.length() == 0,
                        rx.text("No products yet. Click Add product to create one."),
                    ),
                ),
                _checkout_log(),
                spacing="4",
                width="100%",
                align="start",
            ),
            title="Admin",
            wide=True,
        ),
        _form_dialog(),
    )
