"""Admin inventory UI (components only)."""

from __future__ import annotations

import reflex as rx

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
                "Name, category/description, price, stock, and stock tag.",
                size="2",
                margin_bottom="3",
            ),
            rx.vstack(
                rx.text("Item name", size="2", weight="medium"),
                rx.input(
                    value=InventoryState.form_name,
                    on_change=InventoryState.set_form_name,
                    placeholder="e.g. Acoustic Guitar",
                    width="100%",
                ),
                rx.text("Category / description", size="2", weight="medium"),
                rx.input(
                    value=InventoryState.form_category,
                    on_change=InventoryState.set_form_category,
                    placeholder="e.g. Strings — beginner acoustic",
                    width="100%",
                ),
                rx.hstack(
                    rx.vstack(
                        rx.text("Price", size="2", weight="medium"),
                        rx.input(
                            value=InventoryState.form_price,
                            on_change=InventoryState.set_form_price,
                            placeholder="0.00",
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
                rx.text(item["category"], size="1", color=rx.color("gray", 10)),
                spacing="1",
                align="start",
            )
        ),
        rx.table.cell(rx.text(f'${item["price"]}')),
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


def admin_inventory_view() -> rx.Component:
    return rx.fragment(
        app_shell(
            rx.vstack(
                rx.hstack(
                    rx.vstack(
                        rx.heading("Inventory management", size="7"),
                        rx.text(
                            "Create, edit, archive, and tag stock for the User storefront.",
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
                        "Refresh",
                        on_click=InventoryState.load_admin_inventory,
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
                spacing="4",
                width="100%",
                align="start",
            ),
            title="Admin",
            wide=True,
        ),
        _form_dialog(),
    )
