"""User storefront + cart UI (components only)."""

from __future__ import annotations

import reflex as rx

from reflex_app.cart_state import CartState
from reflex_app.components.badges import stock_badge
from reflex_app.components.layout import app_shell
from reflex_app.inventory_state import InventoryState


def _product_card(item: dict) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.badge(item["category"], variant="soft", size="1"),
                rx.spacer(),
                stock_badge(item),
                width="100%",
                align="center",
            ),
            rx.heading(item["name"], size="4"),
            rx.text(
                item["description"],
                size="2",
                color=rx.color("gray", 11),
            ),
            rx.spacer(),
            rx.hstack(
                rx.text(item["price_label"], weight="bold", size="5"),
                rx.spacer(),
                rx.text(item["stock_quantity"], " in stock", size="2"),
                width="100%",
                align="center",
            ),
            rx.button(
                "Add to cart",
                on_click=lambda: CartState.add_to_cart(item["id"]),
                width="100%",
                variant=rx.cond(item["stock_quantity"] == 0, "soft", "solid"),
            ),
            spacing="3",
            align="start",
            width="100%",
            height="100%",
        ),
        padding="1.25rem",
        border_radius="12px",
        background=rx.color("gray", 1),
        border=f"1px solid {rx.color('gray', 5)}",
        width="100%",
        height="100%",
    )


def _cart_line(line: dict) -> rx.Component:
    return rx.hstack(
        rx.vstack(
            rx.text(line["name"], weight="medium"),
            rx.text(
                line["price_label"],
                " each",
                size="1",
                color=rx.color("gray", 10),
            ),
            align="start",
            spacing="1",
            flex="1",
        ),
        rx.hstack(
            rx.icon_button(
                rx.icon("minus"),
                size="1",
                variant="soft",
                on_click=lambda: CartState.decrement(line["item_id"]),
            ),
            rx.badge(line["quantity"], variant="soft", size="2"),
            rx.icon_button(
                rx.icon("plus"),
                size="1",
                variant="soft",
                on_click=lambda: CartState.increment(line["item_id"]),
            ),
            spacing="2",
            align="center",
        ),
        rx.text(line["line_total_label"], weight="bold", min_width="5.5rem"),
        rx.icon_button(
            rx.icon("trash-2"),
            size="1",
            variant="ghost",
            color_scheme="red",
            on_click=lambda: CartState.remove_from_cart(line["item_id"]),
        ),
        width="100%",
        align="center",
        spacing="3",
        padding_y="2",
        border_bottom=f"1px solid {rx.color('gray', 4)}",
    )


def _cart_panel() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.heading("Cart", size="5"),
                rx.badge(
                    CartState.cart_count,
                    color_scheme="blue",
                    variant="solid",
                ),
                spacing="2",
                align="center",
            ),
            rx.cond(
                CartState.cart_error != "",
                rx.callout(
                    CartState.cart_error,
                    icon="triangle_alert",
                    color_scheme="red",
                    size="1",
                    width="100%",
                ),
            ),
            rx.cond(
                CartState.checkout_message != "",
                rx.callout(
                    CartState.checkout_message,
                    icon="check",
                    color_scheme="green",
                    width="100%",
                ),
            ),
            rx.cond(
                CartState.cart_is_empty,
                rx.text(
                    "Your cart is empty. Add products from the storefront.",
                    size="2",
                    color=rx.color("gray", 10),
                ),
                rx.vstack(
                    rx.foreach(CartState.cart_lines, _cart_line),
                    rx.hstack(
                        rx.text("Total", weight="bold", size="4"),
                        rx.spacer(),
                        rx.text(
                            CartState.cart_total_label,
                            weight="bold",
                            size="5",
                        ),
                        width="100%",
                        align="center",
                        padding_top="3",
                    ),
                    rx.button(
                        rx.cond(CartState.checking_out, "Checking out…", "Checkout"),
                        on_click=CartState.checkout,
                        loading=CartState.checking_out,
                        width="100%",
                        size="3",
                        color_scheme="blue",
                    ),
                    spacing="2",
                    width="100%",
                ),
            ),
            spacing="3",
            width="100%",
            align="start",
        ),
        padding="1.25rem",
        border_radius="12px",
        background=rx.color("gray", 1),
        border=f"1px solid {rx.color('gray', 5)}",
        width="100%",
        position="sticky",
        top="1rem",
    )


def user_storefront_view() -> rx.Component:
    return app_shell(
        rx.vstack(
            rx.heading("Online Musical Instrument Store", size="7"),
            rx.text(
                "140 curated instruments & accessories across 7 departments — "
                "browse, filter, add to cart, and check out in PHP.",
                color=rx.color("gray", 11),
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
            rx.hstack(
                rx.input(
                    placeholder="Search instruments…",
                    value=InventoryState.search_query,
                    on_change=InventoryState.set_search_query,
                    width="100%",
                    max_width="28rem",
                    size="3",
                ),
                rx.select.root(
                    rx.select.trigger(placeholder="Department", min_width="16rem"),
                    rx.select.content(
                        rx.select.item("All departments", value="All"),
                        rx.foreach(
                            InventoryState.departments,
                            lambda dept: rx.select.item(dept, value=dept),
                        ),
                    ),
                    value=InventoryState.category_filter,
                    on_change=InventoryState.set_category_filter,
                ),
                rx.badge(
                    InventoryState.visible_count,
                    " items",
                    variant="soft",
                    size="2",
                ),
                spacing="3",
                width="100%",
                align="center",
                wrap="wrap",
            ),
            rx.flex(
                rx.box(
                    rx.cond(
                        InventoryState.loading,
                        rx.text("Loading store…"),
                        rx.grid(
                            rx.foreach(InventoryState.visible_items, _product_card),
                            columns=rx.breakpoints(
                                initial="1", sm="2", lg="3", xl="4"
                            ),
                            spacing="4",
                            width="100%",
                        ),
                    ),
                    rx.cond(
                        InventoryState.loading,
                        rx.fragment(),
                        rx.cond(
                            InventoryState.visible_count == 0,
                            rx.callout(
                                "No products match this department or search.",
                                icon="info",
                                color_scheme="gray",
                                width="100%",
                                margin_top="3",
                            ),
                        ),
                    ),
                    flex="1",
                    width="100%",
                    min_width="0",
                ),
                rx.box(
                    _cart_panel(),
                    width={"initial": "100%", "md": "22rem", "lg": "24rem"},
                    flex_shrink="0",
                ),
                direction={"initial": "column", "md": "row"},
                spacing="5",
                width="100%",
                align="start",
            ),
            rx.button(
                "Refresh catalog",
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
