"""Admin inventory UI (components only)."""

from __future__ import annotations

import reflex as rx

from reflex_app.admin_sync_state import AdminSyncState
from reflex_app.components.badges import stock_badge
from reflex_app.components.layout import app_shell
from reflex_app.inventory_state import InventoryState
from reflex_app.inventory_store import LOW_STOCK_THRESHOLD, OVERSTOCK_THRESHOLD


def _form_dialog() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                rx.cond(
                    InventoryState.form_mode == "create",
                    "Add product",
                    "Edit product",
                )
            ),
            rx.dialog.description(
                "Name, department, store description, PHP price, stock, and tag.",
                size="2",
                margin_bottom="3",
            ),
            rx.vstack(
                rx.text("Item name", size="2", weight="medium"),
                rx.input(
                    value=InventoryState.form_name,
                    on_change=InventoryState.set_form_name,
                    placeholder="e.g. Cutaway Acoustic-Electric Guitar",
                    width="100%",
                ),
                rx.text("Department", size="2", weight="medium"),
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
                rx.text("Store description", size="2", weight="medium"),
                rx.text_area(
                    value=InventoryState.form_description,
                    on_change=InventoryState.set_form_description,
                    placeholder="Storefront copy for shoppers…",
                    width="100%",
                    rows="3",
                ),
                rx.hstack(
                    rx.vstack(
                        rx.text("Price", size="2", weight="medium"),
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
                        rx.text("Stock quantity", size="2", weight="medium"),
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
                rx.text("Stock status tag", size="2", weight="medium"),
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
                    color=rx.color("gray", 10),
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
                    rx.button("Cancel", variant="soft", color_scheme="gray"),
                ),
                rx.button("Save", on_click=InventoryState.save_form),
                spacing="3",
                justify="end",
                width="100%",
                margin_top="3",
            ),
            max_width="28rem",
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
                rx.text(item["name"], weight="bold"),
                rx.text(item["category"], size="1", color=rx.color("accent", 11)),
                rx.text(item["description"], size="1", color=rx.color("gray", 10)),
                spacing="1",
                align="start",
                max_width="28rem",
            )
        ),
        rx.table.cell(rx.text(item["price_label"])),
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
                rx.badge("Active", color_scheme="green", variant="outline"),
            )
        ),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    "Edit",
                    size="1",
                    variant="soft",
                    on_click=lambda: InventoryState.open_edit(item["id"]),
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
            rx.badge("Live update", color_scheme="green", variant="solid"),
            rx.badge("Auto-sync", color_scheme="gray", variant="soft"),
        ),
        rx.text(AdminSyncState.sync_note, size="2", color=rx.color("gray", 11)),
        rx.spacer(),
        rx.text(
            "Last sync ",
            AdminSyncState.last_synced_label,
            size="1",
            color=rx.color("gray", 10),
        ),
        # Poll every 3s: updates stock from User checkouts + order log.
        rx.moment(
            interval=3000,
            on_change=AdminSyncState.poll_admin_sync,
            display="none",
        ),
        width="100%",
        align="center",
        padding="0.75rem 1rem",
        border_radius="10px",
        background=rx.color("gray", 1),
        border=f"1px solid {rx.color('gray', 5)}",
    )


def _checkout_log() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.heading("Checkout / order log", size="5"),
            rx.badge(
                AdminSyncState.order_count,
                color_scheme="blue",
                variant="soft",
            ),
            spacing="2",
            align="center",
        ),
        rx.text(
            "Incoming User checkouts appear here automatically. "
            "Stock in the table above updates from the same sync.",
            size="2",
            color=rx.color("gray", 11),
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
                        rx.heading("Inventory management", size="7"),
                        rx.text(
                            "Create, edit, archive, and tag stock. "
                            "Checkout deductions sync live into this dashboard.",
                            color=rx.color("gray", 11),
                        ),
                        align="start",
                        spacing="1",
                    ),
                    rx.spacer(),
                    rx.button("Add product", on_click=InventoryState.open_create),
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
                        color=rx.color("gray", 10),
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
                    rx.text("Loading inventory…"),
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
