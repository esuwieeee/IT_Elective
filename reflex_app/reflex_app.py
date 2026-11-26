"""Reflex app: dual login + Admin inventory CRUD + User storefront."""

from __future__ import annotations

import reflex as rx

from reflex_app.auth import AuthState
from reflex_app.inventory_state import InventoryState
from reflex_app.inventory_store import LOW_STOCK_THRESHOLD, OVERSTOCK_THRESHOLD


def _shell(*children, title: str, wide: bool = False) -> rx.Component:
    return rx.box(
        rx.color_mode.button(position="top-right"),
        rx.container(
            rx.hstack(
                rx.heading(title, size="6"),
                rx.spacer(),
                rx.hstack(
                    rx.badge(
                        AuthState.auth_role,
                        color_scheme=rx.cond(AuthState.is_admin, "tomato", "blue"),
                        variant="soft",
                        high_contrast=True,
                    ),
                    rx.text(AuthState.auth_name, size="2", color=rx.color("gray", 11)),
                    rx.button("Log out", on_click=AuthState.logout, variant="ghost", size="2"),
                    spacing="3",
                    align="center",
                ),
                width="100%",
                align="center",
                padding_y="4",
                border_bottom=f"1px solid {rx.color('gray', 5)}",
                margin_bottom="6",
            ),
            *children,
            max_width="72rem" if wide else "48rem",
            padding_bottom="4rem",
        ),
        min_height="100vh",
        background=(
            f"linear-gradient(165deg, {rx.color('gray', 2)} 0%, "
            f"{rx.color('accent', 2)} 100%)"
        ),
    )


def _role_toggle() -> rx.Component:
    return rx.hstack(
        rx.button(
            "Admin",
            on_click=AuthState.select_admin,
            variant=rx.cond(AuthState.selected_role == "admin", "solid", "soft"),
            color_scheme="tomato",
            flex="1",
        ),
        rx.button(
            "User",
            on_click=AuthState.select_user,
            variant=rx.cond(AuthState.selected_role == "user", "solid", "soft"),
            color_scheme="blue",
            flex="1",
        ),
        width="100%",
        spacing="2",
    )


def _stock_badge(item: dict) -> rx.Component:
    return rx.badge(
        item["tag_label"],
        color_scheme=rx.match(
            item["effective_tag"],
            ("low_stock", "amber"),
            ("overstock", "purple"),
            ("normal", "green"),
            "gray",
        ),
        variant="soft",
    )


def login_page() -> rx.Component:
    return rx.box(
        rx.color_mode.button(position="top-right"),
        rx.center(
            rx.vstack(
                rx.vstack(
                    rx.heading("Sign in", size="8"),
                    rx.text(
                        "Choose an account type, then enter your credentials.",
                        size="3",
                        color=rx.color("gray", 11),
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.vstack(
                    rx.text("Account type", size="2", weight="medium"),
                    _role_toggle(),
                    width="100%",
                    spacing="2",
                ),
                rx.vstack(
                    rx.text("Email", size="2", weight="medium"),
                    rx.input(
                        placeholder="you@example.com",
                        value=AuthState.email,
                        on_change=AuthState.set_email,
                        width="100%",
                        size="3",
                    ),
                    rx.text("Password", size="2", weight="medium"),
                    rx.input(
                        placeholder="••••••••",
                        type="password",
                        value=AuthState.password,
                        on_change=AuthState.set_password,
                        width="100%",
                        size="3",
                    ),
                    spacing="2",
                    width="100%",
                ),
                rx.cond(
                    AuthState.error,
                    rx.callout(
                        AuthState.error,
                        icon="triangle_alert",
                        color_scheme="red",
                        width="100%",
                        size="1",
                    ),
                ),
                rx.button(
                    rx.cond(AuthState.loading, "Signing in…", "Sign in"),
                    on_click=AuthState.login,
                    loading=AuthState.loading,
                    width="100%",
                    size="3",
                    color_scheme=rx.cond(
                        AuthState.selected_role == "admin", "tomato", "blue"
                    ),
                ),
                spacing="5",
                width="100%",
                max_width="24rem",
                padding="2rem",
                border_radius="12px",
                background=rx.color("gray", 1),
                border=f"1px solid {rx.color('gray', 5)}",
                box_shadow="0 12px 40px rgba(0,0,0,0.08)",
            ),
            min_height="100vh",
            padding="1.5rem",
        ),
        background=(
            f"radial-gradient(ellipse at top, {rx.color('accent', 3)}, "
            f"{rx.color('gray', 2)} 55%)"
        ),
        min_height="100vh",
    )


def _inventory_form_dialog() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                rx.cond(InventoryState.form_mode == "create", "Add product", "Edit product")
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
                    InventoryState.form_error,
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


def _admin_item_row(item: dict) -> rx.Component:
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
                _stock_badge(item),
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
            )
        ),
        align="center",
    )


def admin_page() -> rx.Component:
    return rx.fragment(
        _shell(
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
                    InventoryState.error,
                    rx.callout(
                        InventoryState.error,
                        icon="triangle_alert",
                        color_scheme="red",
                        width="100%",
                    ),
                ),
                rx.cond(
                    InventoryState.success,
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
                                rx.foreach(InventoryState.items, _admin_item_row),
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
        _inventory_form_dialog(),
    )


def _storefront_card(item: dict) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.heading(item["name"], size="4"),
                rx.spacer(),
                _stock_badge(item),
                width="100%",
                align="center",
            ),
            rx.text(item["category"], size="2", color=rx.color("gray", 11)),
            rx.hstack(
                rx.text(f'${item["price"]}', weight="bold", size="5"),
                rx.spacer(),
                rx.text(f'{item["stock_quantity"]} in stock', size="2"),
                width="100%",
                align="center",
            ),
            spacing="3",
            align="start",
            width="100%",
        ),
        padding="1.25rem",
        border_radius="12px",
        background=rx.color("gray", 1),
        border=f"1px solid {rx.color('gray', 5)}",
        width="100%",
    )


def user_page() -> rx.Component:
    return _shell(
        rx.vstack(
            rx.heading("Storefront", size="7"),
            rx.text(
                "Active products only — archived items are hidden by Admins.",
                color=rx.color("gray", 11),
            ),
            rx.cond(
                InventoryState.error,
                rx.callout(
                    InventoryState.error,
                    icon="triangle_alert",
                    color_scheme="red",
                    width="100%",
                ),
            ),
            rx.cond(
                InventoryState.loading,
                rx.text("Loading store…"),
                rx.vstack(
                    rx.foreach(InventoryState.items, _storefront_card),
                    spacing="3",
                    width="100%",
                ),
            ),
            rx.cond(
                InventoryState.loading,
                rx.fragment(),
                rx.cond(
                    InventoryState.items.length() == 0,
                    rx.callout(
                        "No products available right now.",
                        icon="info",
                        color_scheme="gray",
                        width="100%",
                    ),
                ),
            ),
            rx.button(
                "Refresh",
                on_click=InventoryState.load_storefront,
                variant="soft",
            ),
            spacing="5",
            width="100%",
            align="start",
        ),
        title="User",
        wide=True,
    )


def index() -> rx.Component:
    return rx.fragment(
        rx.center(
            rx.text("Redirecting…", color=rx.color("gray", 11)),
            min_height="100vh",
        )
    )


app = rx.App()
app.add_page(
    index,
    route="/",
    title="Inventory · Sign in",
    on_load=AuthState.redirect_from_index,
)
app.add_page(
    login_page,
    route="/login",
    title="Sign in · Admin or User",
    on_load=AuthState.redirect_if_logged_in,
)
app.add_page(
    admin_page,
    route="/admin",
    title="Admin · Inventory",
    on_load=[AuthState.require_admin, InventoryState.load_admin_inventory],
)
app.add_page(
    user_page,
    route="/user",
    title="Storefront",
    on_load=[AuthState.require_user, InventoryState.load_storefront],
)
