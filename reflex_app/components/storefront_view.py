"""User storefront + Chamber Bag — Opus & Pearl Reflex UI."""

from __future__ import annotations

import reflex as rx

from reflex_app.cart_state import CartState
from reflex_app.components.badges import stock_badge_on_image
from reflex_app.components.layout import (
    app_shell,
    mobile_chamber_bag_fab,
    require_user_view,
)
from reflex_app.inventory_state import InventoryState
from reflex_app.theme import (
    FONT_DISPLAY,
    FONT_RECEIPT,
    INVERSE_SURFACE,
    ON_SURFACE,
    ON_SURFACE_VARIANT,
    OUTLINE_VARIANT,
    PRIMARY,
    PRIMARY_CONTAINER,
    PRIMARY_FIXED,
    SECONDARY,
    SHADOW_HEADER,
    SHADOW_HOVER,
    SHADOW_SOFT,
    SURFACE_CONTAINER,
    SURFACE_HIGH,
    SURFACE_HIGHEST,
    SURFACE_LOW,
    SURFACE_LOWEST,
    TERTIARY_FIXED,
)


def _ambient_auras() -> rx.Component:
    # Decorative only — clipped on small screens via CSS to avoid sideways scroll.
    return rx.fragment(
        rx.box(
            position="absolute",
            top="-6rem",
            left="10%",
            width="28rem",
            height="28rem",
            border_radius="999px",
            background="radial-gradient(circle, rgba(255,224,136,0.28), transparent 70%)",
            filter="blur(40px)",
            pointer_events="none",
            z_index="0",
            class_name="ambient-aura",
        ),
        rx.box(
            position="absolute",
            top="8rem",
            right="5%",
            width="26rem",
            height="26rem",
            border_radius="999px",
            background=f"radial-gradient(circle, {TERTIARY_FIXED}55, transparent 70%)",
            filter="blur(48px)",
            pointer_events="none",
            z_index="0",
            class_name="ambient-aura",
        ),
    )


def _hero() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.box(
                width="0.5rem",
                height="0.5rem",
                border_radius="999px",
                background=PRIMARY_CONTAINER,
                box_shadow="0 0 8px rgba(212,175,55,0.6)",
                flex_shrink="0",
            ),
            rx.text(
                "Haute Lutherie Catalog · Autumn Store",
                font_size=["0.62rem", "0.66rem", "0.7rem"],
                font_weight="700",
                letter_spacing=["0.08em", "0.12em", "0.18em"],
                text_transform="uppercase",
                color=PRIMARY,
                line_height="1.35",
            ),
            spacing="2",
            align="center",
            width="100%",
            wrap="wrap",
        ),
        rx.heading(
            "The Chamber Collection",
            font_family=FONT_DISPLAY,
            font_size=["1.85rem", "2.35rem", "3.25rem"],
            font_weight="500",
            line_height="1.1",
            letter_spacing="-0.02em",
            color=ON_SURFACE,
        ),
        rx.text(
            "140 curated instruments across seven departments — "
            "certified stock, PHP pricing, and private store checkout.",
            color=ON_SURFACE_VARIANT,
            font_size=["0.95rem", "1rem", "1.05rem"],
            line_height="1.65",
            max_width="40rem",
        ),
        spacing="3",
        align="start",
        width="100%",
        max_width="42rem",
        padding_bottom=["1rem", "1.25rem", "1.5rem"],
        position="relative",
        z_index="1",
    )


def _dept_pill(dept: str) -> rx.Component:
    active = InventoryState.category_filter == dept
    return rx.button(
        dept,
        on_click=lambda: InventoryState.set_category_filter(dept),
        size="1",
        style={
            "background": rx.cond(active, SURFACE_HIGH, "transparent"),
            "color": rx.cond(active, ON_SURFACE, ON_SURFACE_VARIANT),
            "text_transform": "uppercase",
            "letter_spacing": "0.1em",
            "font_size": "0.65rem",
            "font_weight": "700",
            "border_radius": "0.5rem",
            "padding_x": "0.85rem",
            "height": "2.25rem",
        },
    )


def _filters() -> rx.Component:
    return rx.hstack(
        rx.hstack(
            rx.button(
                "All Instruments",
                on_click=lambda: InventoryState.set_category_filter("All"),
                size="1",
                style={
                    "background": rx.cond(
                        InventoryState.category_filter == "All",
                        SURFACE_HIGH,
                        "transparent",
                    ),
                    "color": rx.cond(
                        InventoryState.category_filter == "All",
                        ON_SURFACE,
                        ON_SURFACE_VARIANT,
                    ),
                    "text_transform": "uppercase",
                    "letter_spacing": "0.1em",
                    "font_size": "0.65rem",
                    "font_weight": "700",
                    "border_radius": "0.5rem",
                    "padding_x": "0.85rem",
                    "height": "2.25rem",
                },
            ),
            rx.foreach(InventoryState.departments, _dept_pill),
            spacing="1",
            wrap="wrap",
            align="center",
            flex="1",
        ),
        rx.hstack(
            rx.icon("search", size=18, color="#1a1c1e"),
            rx.input(
                placeholder="Search the store…",
                value=InventoryState.search_query,
                on_change=InventoryState.set_search_query,
                variant="surface",
                width=["100%", "14rem", "16rem"],
                class_name="store-search",
                debounce_timeout=0,
                style={
                    "background": "transparent",
                    "box_shadow": "none",
                    "color": "#1a1c1e",
                    "caret_color": "#1a1c1e",
                    "--rx-input-height": "2rem",
                },
            ),
            spacing="2",
            align="center",
            padding_x="1rem",
            padding_y="0.35rem",
            border_radius="999px",
            background=SURFACE_LOWEST,
            border=f"1px solid {OUTLINE_VARIANT}88",
            box_shadow="0 2px 8px rgba(30,32,34,0.02)",
            class_name="store-search",
            width=["100%", "auto"],
            flex_shrink="0",
        ),
        width="100%",
        align="center",
        justify="between",
        wrap="wrap",
        spacing="3",
        position="relative",
        z_index="1",
    )


def _product_visual(item: dict) -> rx.Component:
    return rx.box(
        # Plain <img> so Supabase custom photos and local assets both render.
        rx.el.img(
            src=item["image_url"],
            alt=item["name"],
            style={
                "width": "100%",
                "height": "100%",
                "objectFit": "cover",
                "objectPosition": "center",
                "display": "block",
                "transition": "transform 0.7s ease",
            },
        ),
        # Soft gold wash so cards stay on-brand
        rx.box(
            position="absolute",
            inset="0",
            background=(
                "linear-gradient(180deg, rgba(249,249,252,0.05) 40%, "
                "rgba(36,26,0,0.28) 100%)"
            ),
            pointer_events="none",
        ),
        width="100%",
        height="16rem",
        border_radius="0.5rem",
        background=SURFACE_CONTAINER,
        position="relative",
        overflow="hidden",
        class_name="product-visual",
    )


def _product_card(item: dict) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.box(
                _product_visual(item),
                rx.box(
                    stock_badge_on_image(item),
                    position="absolute",
                    top="0.75rem",
                    left="0.75rem",
                    z_index="2",
                ),
                position="relative",
                width="100%",
            ),
            rx.vstack(
                rx.text(
                    item["category"],
                    font_size="0.65rem",
                    font_weight="700",
                    letter_spacing="0.14em",
                    text_transform="uppercase",
                    color=PRIMARY,
                ),
                rx.heading(
                    item["name"],
                    font_family=FONT_DISPLAY,
                    font_size="1.35rem",
                    font_weight="500",
                    line_height="1.25",
                    color=ON_SURFACE,
                ),
                rx.text(
                    item["description"],
                    font_size="0.9rem",
                    color=ON_SURFACE_VARIANT,
                    line_height="1.55",
                    overflow="hidden",
                    display="-webkit-box",
                    style={
                        "-webkit-line-clamp": "2",
                        "-webkit-box-orient": "vertical",
                    },
                ),
                spacing="2",
                align="start",
                width="100%",
            ),
            rx.spacer(),
            rx.hstack(
                rx.text(
                    item["price_label"],
                    font_family=FONT_DISPLAY,
                    font_size="1.35rem",
                    font_weight="600",
                    color=ON_SURFACE,
                ),
                rx.spacer(),
                rx.text(
                    item["stock_quantity"],
                    " primed",
                    font_size="0.75rem",
                    color=SECONDARY,
                ),
                width="100%",
                align="center",
            ),
            rx.hstack(
                rx.text(
                    "Qty",
                    font_size="0.7rem",
                    font_weight="700",
                    letter_spacing="0.08em",
                    text_transform="uppercase",
                    color=SECONDARY,
                ),
                rx.icon_button(
                    rx.icon("minus", size=14),
                    size="1",
                    variant="soft",
                    on_click=lambda: InventoryState.bump_order_qty(item["id"], -1),
                    style={"background": SURFACE_HIGH, "color": ON_SURFACE},
                ),
                rx.center(
                    rx.text(
                        item["order_qty"],
                        font_size="0.9rem",
                        font_weight="700",
                        color=ON_SURFACE,
                    ),
                    min_width="2rem",
                    height="2rem",
                    border_radius="0.25rem",
                    background=SURFACE_LOW,
                    border=f"1px solid {OUTLINE_VARIANT}55",
                ),
                rx.icon_button(
                    rx.icon("plus", size=14),
                    size="1",
                    variant="soft",
                    on_click=lambda: InventoryState.bump_order_qty(item["id"], 1),
                    style={"background": SURFACE_HIGH, "color": ON_SURFACE},
                ),
                rx.spacer(),
                spacing="2",
                align="center",
                width="100%",
            ),
            rx.hstack(
                rx.button(
                    rx.hstack(
                        rx.icon("shield-check", size=16),
                        rx.text("Add to Chamber"),
                        spacing="2",
                        align="center",
                    ),
                    on_click=lambda: CartState.add_selected_qty(item["id"]),
                    flex="1",
                    style={
                        "background": INVERSE_SURFACE,
                        "color": PRIMARY_FIXED,
                        "text_transform": "uppercase",
                        "letter_spacing": "0.08em",
                        "font_size": "0.65rem",
                        "font_weight": "700",
                        "border_radius": "0.25rem",
                        "height": "2.75rem",
                    },
                ),
                rx.icon_button(
                    rx.icon("shopping_cart", size=18),
                    on_click=lambda: CartState.add_selected_qty(item["id"]),
                    variant="soft",
                    style={
                        "background": SURFACE_HIGH,
                        "color": ON_SURFACE,
                        "border_radius": "0.25rem",
                        "height": "2.75rem",
                        "width": "2.75rem",
                    },
                ),
                spacing="2",
                width="100%",
            ),
            spacing="4",
            align="start",
            width="100%",
            height="100%",
        ),
        padding=["0.75rem", "0.85rem"],
        border_radius="0.75rem",
        background=SURFACE_LOWEST,
        box_shadow=SHADOW_SOFT,
        border=f"1px solid {OUTLINE_VARIANT}40",
        width="100%",
        min_width="0",
        class_name="product-card",
        height="100%",
        transition="box-shadow 0.35s ease, transform 0.35s ease",
        _hover={"box_shadow": SHADOW_HOVER, "transform": "translateY(-2px)"},
    )


def _cart_line(line: dict) -> rx.Component:
    """Compact stacked cart row — wraps long names so the bag stays narrow."""
    return rx.vstack(
        rx.hstack(
            rx.text(
                line["name"],
                font_family=FONT_DISPLAY,
                font_size="0.9rem",
                font_weight="500",
                line_height="1.35",
                flex="1",
                min_width="0",
                overflow_wrap="anywhere",
                word_break="break-word",
            ),
            rx.icon_button(
                rx.icon("trash-2", size=14),
                size="1",
                variant="ghost",
                color_scheme="red",
                flex_shrink="0",
                on_click=lambda: CartState.remove_from_cart(line["item_id"]),
            ),
            width="100%",
            align="start",
            spacing="2",
        ),
        rx.text(
            line["price_label"],
            " each",
            font_size="0.7rem",
            color=SECONDARY,
        ),
        rx.hstack(
            rx.hstack(
                rx.icon_button(
                    rx.icon("minus", size=14),
                    size="1",
                    variant="soft",
                    on_click=lambda: CartState.decrement(line["item_id"]),
                    style={"background": SURFACE_HIGH},
                ),
                rx.center(
                    rx.text(
                        line["quantity"],
                        font_size="0.85rem",
                        font_weight="700",
                        color=ON_SURFACE,
                    ),
                    min_width="1.75rem",
                    height="1.75rem",
                    border_radius="0.25rem",
                    background=SURFACE_LOW,
                    border=f"1px solid {OUTLINE_VARIANT}55",
                ),
                rx.icon_button(
                    rx.icon("plus", size=14),
                    size="1",
                    variant="soft",
                    on_click=lambda: CartState.increment(line["item_id"]),
                    style={"background": SURFACE_HIGH},
                ),
                spacing="1",
                align="center",
            ),
            rx.spacer(),
            rx.text(
                line["line_total_label"],
                font_weight="700",
                font_size="0.9rem",
                flex_shrink="0",
            ),
            width="100%",
            align="center",
        ),
        width="100%",
        align="start",
        spacing="2",
        padding_y="0.75rem",
        border_bottom=f"1px solid {OUTLINE_VARIANT}55",
    )


def _receipt_dash() -> rx.Component:
    return rx.text(
        "- - - - - - - - - - - - - - - - - - - -",
        font_family=FONT_RECEIPT,
        font_size="0.7rem",
        letter_spacing="0.04em",
        color="#1a1c1e",
        text_align="center",
        width="100%",
        white_space="nowrap",
        overflow="hidden",
    )


def _receipt_line(line: dict) -> rx.Component:
    return rx.vstack(
        rx.text(
            line["name"],
            font_family=FONT_RECEIPT,
            font_size="0.72rem",
            font_weight="500",
            color="#1a1c1e",
            width="100%",
            line_height="1.35",
        ),
        rx.hstack(
            rx.text(
                line["quantity"],
                " x ",
                line["price_label"],
                font_family=FONT_RECEIPT,
                font_size="0.72rem",
                color="#3a3c3e",
            ),
            rx.spacer(),
            rx.text(
                line["line_total_label"],
                font_family=FONT_RECEIPT,
                font_size="0.72rem",
                font_weight="600",
                color="#1a1c1e",
            ),
            width="100%",
            align="center",
        ),
        spacing="0",
        width="100%",
        align="start",
        padding_y="0.28rem",
    )


def _receipt_barcode() -> rx.Component:
    bars = []
    # Decorative barcode strips — visual only, keyed for Reflex.
    pattern = (2, 1, 3, 1, 2, 4, 1, 2, 1, 3, 2, 1, 4, 2, 1, 2, 3, 1, 2, 1, 4, 1, 2, 3, 1, 2)
    for index, width in enumerate(pattern):
        bars.append(
            rx.box(
                width=f"{width}px",
                height="100%" if index % 5 else "85%",
                background="#1a1c1e",
                align_self="flex-end" if index % 5 else "stretch",
            )
        )
    return rx.hstack(
        *bars,
        class_name="store-receipt-barcode",
        width="100%",
        justify="center",
        align="end",
        spacing="1",
    )


def _store_receipt_slip() -> rx.Component:
    """Paper thermal-style receipt body shown on screen after checkout."""
    return rx.box(
        rx.vstack(
            rx.text(
                "*** OPUS & PEARL ***",
                font_family=FONT_RECEIPT,
                font_size="0.95rem",
                font_weight="700",
                letter_spacing="0.04em",
                text_align="center",
                width="100%",
                color="#1a1c1e",
            ),
            rx.text(
                "MUSICAL INSTRUMENT STORE",
                font_family=FONT_RECEIPT,
                font_size="0.62rem",
                letter_spacing="0.12em",
                text_align="center",
                width="100%",
                color="#3a3c3e",
            ),
            rx.text(
                "Manila · PHP",
                font_family=FONT_RECEIPT,
                font_size="0.65rem",
                text_align="center",
                width="100%",
                color="#3a3c3e",
            ),
            _receipt_dash(),
            rx.text(
                "SALES RECEIPT",
                font_family=FONT_RECEIPT,
                font_size="0.78rem",
                font_weight="700",
                letter_spacing="0.14em",
                text_align="center",
                width="100%",
                color="#1a1c1e",
            ),
            _receipt_dash(),
            rx.vstack(
                rx.hstack(
                    rx.text("DATE", font_family=FONT_RECEIPT, font_size="0.65rem"),
                    rx.spacer(),
                    rx.text(
                        CartState.receipt_when,
                        font_family=FONT_RECEIPT,
                        font_size="0.65rem",
                        text_align="right",
                    ),
                    width="100%",
                ),
                rx.hstack(
                    rx.text("ORDER", font_family=FONT_RECEIPT, font_size="0.65rem"),
                    rx.spacer(),
                    rx.text(
                        CartState.receipt_short_id,
                        font_family=FONT_RECEIPT,
                        font_size="0.65rem",
                        font_weight="600",
                    ),
                    width="100%",
                ),
                rx.hstack(
                    rx.text("CASHIER", font_family=FONT_RECEIPT, font_size="0.65rem"),
                    rx.spacer(),
                    rx.text(
                        "STORE DESK",
                        font_family=FONT_RECEIPT,
                        font_size="0.65rem",
                    ),
                    width="100%",
                ),
                rx.hstack(
                    rx.text("CUSTOMER", font_family=FONT_RECEIPT, font_size="0.65rem"),
                    rx.spacer(),
                    rx.text(
                        CartState.receipt_email,
                        font_family=FONT_RECEIPT,
                        font_size="0.58rem",
                        text_align="right",
                        max_width="12rem",
                        overflow="hidden",
                        text_overflow="ellipsis",
                        white_space="nowrap",
                    ),
                    width="100%",
                ),
                spacing="1",
                width="100%",
                align="start",
            ),
            _receipt_dash(),
            rx.foreach(CartState.receipt_lines, _receipt_line),
            _receipt_dash(),
            rx.hstack(
                rx.text(
                    "QTY",
                    font_family=FONT_RECEIPT,
                    font_size="0.7rem",
                    font_weight="600",
                ),
                rx.spacer(),
                rx.text(
                    CartState.receipt_item_count,
                    font_family=FONT_RECEIPT,
                    font_size="0.7rem",
                    font_weight="600",
                ),
                width="100%",
            ),
            rx.hstack(
                rx.text(
                    "TOTAL",
                    font_family=FONT_RECEIPT,
                    font_size="0.95rem",
                    font_weight="700",
                ),
                rx.spacer(),
                rx.text(
                    CartState.receipt_total_label,
                    font_family=FONT_RECEIPT,
                    font_size="0.95rem",
                    font_weight="700",
                ),
                width="100%",
                padding_y="0.2rem",
            ),
            _receipt_dash(),
            rx.text(
                "PAID — THANK YOU",
                font_family=FONT_RECEIPT,
                font_size="0.72rem",
                font_weight="700",
                letter_spacing="0.08em",
                text_align="center",
                width="100%",
            ),
            rx.text(
                "Please keep this receipt",
                font_family=FONT_RECEIPT,
                font_size="0.62rem",
                text_align="center",
                width="100%",
                color="#3a3c3e",
            ),
            rx.text(
                "for your records.",
                font_family=FONT_RECEIPT,
                font_size="0.62rem",
                text_align="center",
                width="100%",
                color="#3a3c3e",
            ),
            _receipt_barcode(),
            rx.text(
                "*",
                CartState.receipt_id,
                "*",
                font_family=FONT_RECEIPT,
                font_size="0.55rem",
                text_align="center",
                width="100%",
                color="#3a3c3e",
                word_break="break-all",
            ),
            spacing="2",
            width="100%",
            align="center",
        ),
        class_name="store-receipt-paper",
    )


def _receipt_overlay() -> rx.Component:
    """Full-screen store receipt after checkout — designed like a paper slip."""
    return rx.cond(
        CartState.receipt_open,
        rx.center(
            rx.vstack(
                _store_receipt_slip(),
                rx.hstack(
                    rx.button(
                        rx.hstack(
                            rx.icon("download", size=16),
                            rx.text("Save receipt"),
                            spacing="2",
                            align="center",
                        ),
                        on_click=CartState.download_receipt,
                        style={
                            "background": INVERSE_SURFACE,
                            "color": PRIMARY_FIXED,
                            "text_transform": "uppercase",
                            "letter_spacing": "0.08em",
                            "font_size": "0.65rem",
                            "font_weight": "700",
                            "border_radius": "0.25rem",
                            "height": "2.75rem",
                            "padding_x": "1.1rem",
                        },
                    ),
                    rx.button(
                        "Close",
                        on_click=CartState.dismiss_receipt,
                        variant="soft",
                        style={
                            "background": "rgba(255,255,255,0.92)",
                            "color": ON_SURFACE,
                            "border_radius": "0.25rem",
                            "height": "2.75rem",
                        },
                    ),
                    spacing="3",
                    class_name="store-receipt-actions",
                    justify="center",
                    width="100%",
                ),
                rx.text(
                    CartState.receipt_filename,
                    font_size="0.7rem",
                    color="rgba(255,255,255,0.72)",
                    text_align="center",
                ),
                rx.text(
                    "On phones: Share sheet or Save Image may open instead of a direct download.",
                    font_size="0.65rem",
                    color="rgba(255,255,255,0.55)",
                    text_align="center",
                    max_width="22rem",
                ),
                spacing="4",
                align="center",
                max_height="92vh",
                overflow_y="auto",
                padding="1rem",
            ),
            position="fixed",
            inset="0",
            z_index="80",
            background="rgba(26, 28, 30, 0.62)",
            backdrop_filter="blur(6px)",
            class_name="store-receipt-backdrop",
        ),
    )


def _receipt_cart_note() -> rx.Component:
    """Chamber Bag shortcut to reopen or save the last store receipt."""
    return rx.box(
        rx.vstack(
            rx.text(
                "Last store receipt",
                font_size="0.65rem",
                font_weight="700",
                letter_spacing="0.14em",
                text_transform="uppercase",
                color=PRIMARY,
            ),
            rx.text(
                "#",
                CartState.receipt_short_id,
                " · ",
                CartState.receipt_total_label,
                font_size="0.85rem",
                font_weight="600",
                color=ON_SURFACE,
            ),
            rx.hstack(
                rx.button(
                    "View receipt",
                    on_click=CartState.show_receipt,
                    flex="1",
                    style={
                        "background": INVERSE_SURFACE,
                        "color": PRIMARY_FIXED,
                        "text_transform": "uppercase",
                        "letter_spacing": "0.08em",
                        "font_size": "0.65rem",
                        "font_weight": "700",
                        "border_radius": "0.25rem",
                        "height": "2.5rem",
                    },
                ),
                rx.button(
                    "Save",
                    on_click=CartState.download_receipt,
                    style={
                        "background": SURFACE_HIGH,
                        "color": ON_SURFACE,
                        "text_transform": "uppercase",
                        "letter_spacing": "0.08em",
                        "font_size": "0.65rem",
                        "font_weight": "700",
                        "border_radius": "0.25rem",
                        "height": "2.5rem",
                    },
                ),
                spacing="2",
                width="100%",
            ),
            spacing="2",
            width="100%",
            align="start",
        ),
        width="100%",
        padding="0.9rem",
        border_radius="0.5rem",
        background=SURFACE_LOW,
        border=f"1px dashed {OUTLINE_VARIANT}",
    )


def _confirm_cart_line(line: dict) -> rx.Component:
    """Read-only Chamber Bag row for the confirm-purchase modal."""
    return rx.vstack(
        rx.text(
            line["name"],
            font_family=FONT_DISPLAY,
            font_size="0.95rem",
            font_weight="500",
            line_height="1.35",
            width="100%",
            overflow_wrap="anywhere",
            word_break="break-word",
            color=ON_SURFACE,
        ),
        rx.hstack(
            rx.text(
                line["quantity"],
                " × ",
                line["price_label"],
                font_size="0.75rem",
                color=SECONDARY,
            ),
            rx.spacer(),
            rx.text(
                line["line_total_label"],
                font_weight="700",
                font_size="0.9rem",
                color=ON_SURFACE,
            ),
            width="100%",
            align="center",
        ),
        width="100%",
        align="start",
        spacing="1",
        padding_y="0.65rem",
        border_bottom=f"1px solid {OUTLINE_VARIANT}55",
    )


def _confirm_checkout_dialog() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                "Confirm purchase",
                font_family=FONT_DISPLAY,
            ),
            rx.dialog.description(
                "Review your Chamber Bag, then confirm to complete checkout.",
                size="2",
                margin_bottom="3",
                color=SECONDARY,
            ),
            rx.vstack(
                rx.text(
                    "Chamber Bag",
                    font_size="0.65rem",
                    font_weight="700",
                    letter_spacing="0.14em",
                    text_transform="uppercase",
                    color=PRIMARY,
                ),
                rx.box(
                    rx.foreach(CartState.cart_lines, _confirm_cart_line),
                    width="100%",
                    max_height="16rem",
                    overflow_y="auto",
                    border=f"1px solid {OUTLINE_VARIANT}55",
                    border_radius="0.5rem",
                    padding_x="0.85rem",
                    background=SURFACE_LOWEST,
                ),
                rx.hstack(
                    rx.text("Total qty", color=SECONDARY, size="2"),
                    rx.spacer(),
                    rx.text(
                        CartState.cart_count,
                        weight="bold",
                        color=ON_SURFACE,
                    ),
                    width="100%",
                ),
                rx.hstack(
                    rx.text("Store total", color=SECONDARY, size="2"),
                    rx.spacer(),
                    rx.text(
                        CartState.cart_total_label,
                        font_family=FONT_DISPLAY,
                        weight="bold",
                        font_size="1.25rem",
                        color=ON_SURFACE,
                    ),
                    width="100%",
                ),
                spacing="3",
                width="100%",
                padding_y="2",
            ),
            rx.hstack(
                rx.dialog.close(
                    rx.button(
                        "Cancel",
                        variant="soft",
                        on_click=CartState.close_confirm_checkout,
                        style={"color": ON_SURFACE},
                    ),
                ),
                rx.dialog.close(
                    rx.button(
                        "Confirm purchase",
                        on_click=CartState.confirm_checkout,
                        style={
                            "background": INVERSE_SURFACE,
                            "color": PRIMARY_FIXED,
                            "text_transform": "uppercase",
                            "letter_spacing": "0.08em",
                            "font_weight": "700",
                            "font_size": "0.7rem",
                        },
                    ),
                ),
                spacing="3",
                justify="end",
                width="100%",
                margin_top="3",
                wrap="wrap",
            ),
            max_width="28rem",
            width="100%",
            margin="0.75rem",
            class_name="mobile-dialog",
        ),
        open=CartState.confirm_open,
        on_open_change=CartState.set_confirm_open,
    )


def _user_live_sync_ticker() -> rx.Component:
    """Silent background sync — no on-page Auto-sync reminder."""
    return rx.moment(
        interval=1000,
        on_change=CartState.on_sync_tick.temporal,
        display="none",
    )


def _history_row(order: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.code(order["short_id"], color_scheme="gray", high_contrast=True)),
        rx.table.cell(rx.text(order["created_label"], size="2", color=ON_SURFACE)),
        rx.table.cell(
            rx.text(
                order["summary"],
                size="2",
                color=SECONDARY,
                white_space="pre-line",
                line_height="1.55",
            )
        ),
        rx.table.cell(
            rx.text(order["total_label"], weight="bold", color=ON_SURFACE)
        ),
        rx.table.cell(
            rx.badge(
                order["item_count"],
                " units",
                variant="soft",
                color_scheme="amber",
            )
        ),
        rx.table.cell(
            rx.button(
                rx.hstack(
                    rx.icon("receipt", size=14),
                    rx.text("View receipt"),
                    spacing="2",
                    align="center",
                ),
                size="1",
                variant="soft",
                on_click=lambda: CartState.view_order_receipt(order["id"]),
                style={
                    "color": ON_SURFACE,
                    "text_transform": "uppercase",
                    "letter_spacing": "0.06em",
                    "font_size": "0.65rem",
                    "font_weight": "700",
                },
            )
        ),
    )


def _purchase_history() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.vstack(
                    rx.text(
                        "Your orders",
                        font_size="0.65rem",
                        font_weight="700",
                        letter_spacing="0.16em",
                        text_transform="uppercase",
                        color=PRIMARY,
                    ),
                    rx.heading(
                        "Purchase History",
                        font_family=FONT_DISPLAY,
                        font_size="1.5rem",
                        font_weight="500",
                    ),
                    rx.text(
                        CartState.history_note,
                        size="2",
                        color=SECONDARY,
                    ),
                    spacing="1",
                    align="start",
                ),
                rx.spacer(),
                rx.badge(
                    CartState.history_count,
                    " orders",
                    variant="soft",
                    style={
                        "background": SURFACE_LOW,
                        "color": ON_SURFACE,
                        "font_weight": "700",
                    },
                ),
                width="100%",
                align="start",
            ),
            rx.cond(
                CartState.has_purchase_history,
                rx.box(
                    rx.table.root(
                        rx.table.header(
                            rx.table.row(
                                rx.table.column_header_cell("Order"),
                                rx.table.column_header_cell("When"),
                                rx.table.column_header_cell("Items"),
                                rx.table.column_header_cell("Total"),
                                rx.table.column_header_cell("Qty"),
                                rx.table.column_header_cell("Receipt"),
                            )
                        ),
                        rx.table.body(
                            rx.foreach(CartState.purchase_history, _history_row)
                        ),
                        width="100%",
                        variant="surface",
                        size="1",
                    ),
                    width="100%",
                    overflow_x="auto",
                    WebkitOverflowScrolling="touch",
                    class_name="mobile-scroll-x",
                ),
                rx.callout(
                    "No purchases yet. Complete a checkout to see your history here — "
                    "it updates live without refreshing.",
                    icon="info",
                    color_scheme="gray",
                    width="100%",
                ),
            ),
            spacing="4",
            width="100%",
            align="start",
        ),
        padding=["1rem", "1.25rem", "1.5rem"],
        border_radius="0.75rem",
        background="rgba(255,255,255,0.92)",
        border=f"1px solid {OUTLINE_VARIANT}55",
        box_shadow=SHADOW_SOFT,
        width="100%",
        class_name="history-panel",
    )


def _cart_panel() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.vstack(
                    rx.text(
                        "Private Checkout",
                        font_size="0.65rem",
                        font_weight="700",
                        letter_spacing="0.16em",
                        text_transform="uppercase",
                        color=PRIMARY,
                    ),
                    rx.heading(
                        "Chamber Bag",
                        font_family=FONT_DISPLAY,
                        font_size="1.25rem",
                        font_weight="500",
                    ),
                    spacing="1",
                    align="start",
                ),
                rx.spacer(),
                rx.center(
                    rx.text(
                        CartState.cart_count,
                        font_size="0.75rem",
                        font_weight="700",
                    ),
                    width="1.75rem",
                    height="1.75rem",
                    border_radius="999px",
                    background=PRIMARY_CONTAINER,
                    color=ON_SURFACE,
                ),
                width="100%",
                align="start",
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
                CartState.has_receipt,
                _receipt_cart_note(),
            ),
            rx.cond(
                CartState.cart_is_empty,
                rx.vstack(
                    rx.icon("shopping-bag", size=32, color=OUTLINE_VARIANT),
                    rx.text(
                        "Your chamber bag is empty. Reserve an instrument from the store.",
                        font_size="0.9rem",
                        color=SECONDARY,
                        text_align="center",
                    ),
                    spacing="3",
                    align="center",
                    width="100%",
                    padding_y="2rem",
                ),
                rx.vstack(
                    rx.foreach(CartState.cart_lines, _cart_line),
                    rx.hstack(
                        rx.text("Store Total", font_weight="600", font_size="1rem"),
                        rx.spacer(),
                        rx.text(
                            CartState.cart_total_label,
                            font_family=FONT_DISPLAY,
                            font_weight="600",
                            font_size="1.35rem",
                        ),
                        width="100%",
                        align="center",
                        padding_top="1rem",
                    ),
                    rx.hstack(
                        rx.text(
                            "Qty ",
                            CartState.cart_count,
                            font_size="0.8rem",
                            font_weight="600",
                            color=SECONDARY,
                        ),
                        rx.spacer(),
                        rx.text(
                            CartState.cart_total_label,
                            font_family=FONT_DISPLAY,
                            font_size="0.95rem",
                            font_weight="600",
                        ),
                        width="100%",
                        align="center",
                        padding_bottom="0.35rem",
                    ),
                    rx.button(
                        rx.cond(
                            CartState.checking_out,
                            "Sealing reservation…",
                            rx.fragment(
                                "Complete store checkout · ",
                                CartState.cart_count,
                                " qty",
                            ),
                        ),
                        on_click=CartState.open_confirm_checkout,
                        loading=CartState.checking_out,
                        width="100%",
                        size="3",
                        style={
                            "background": INVERSE_SURFACE,
                            "color": PRIMARY_FIXED,
                            "text_transform": "uppercase",
                            "letter_spacing": "0.1em",
                            "font_weight": "700",
                            "font_size": "0.7rem",
                            "border_radius": "0.25rem",
                            "height": "3rem",
                        },
                    ),
                    spacing="2",
                    width="100%",
                ),
            ),
            spacing="4",
            width="100%",
            align="start",
            min_width="0",
        ),
        id="chamber-bag",
        class_name="chamber-bag",
        padding=["1rem", "1.1rem"],
        border_radius="0.75rem",
        background="rgba(255,255,255,0.92)",
        backdrop_filter="blur(18px)",
        box_shadow=SHADOW_HEADER,
        border=f"1px solid {OUTLINE_VARIANT}55",
        width="100%",
        min_width="0",
        overflow="visible",
        align_self="flex-start",
        z_index="20",
        margin_top=["0.25rem", "0.25rem", "0"],
    )


def _guarantee() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.text(
                "Provenance",
                font_size="0.7rem",
                font_weight="700",
                letter_spacing="0.16em",
                text_transform="uppercase",
                color=PRIMARY,
            ),
            rx.heading(
                "The Acoustic & Provenance Guarantee",
                font_family=FONT_DISPLAY,
                font_size=["1.75rem", "2.25rem"],
                font_weight="500",
                color=ON_SURFACE,
            ),
            rx.text(
                "Every instrument ships with stock validation at checkout, "
                "atelier tags for readiness, and live inventory sync for the store desk.",
                color=ON_SURFACE_VARIANT,
                max_width="40rem",
                line_height="1.65",
            ),
            spacing="3",
            align="start",
        ),
        width="100%",
        padding_y="3rem",
        margin_top="2rem",
        border_top=f"1px solid {OUTLINE_VARIANT}55",
        position="relative",
        z_index="1",
    )


def user_storefront_view() -> rx.Component:
    """Store Collection: catalog on the left, Chamber Bag sticky on the right."""
    catalog_column = rx.vstack(
        _hero(),
        _user_live_sync_ticker(),
        _filters(),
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
            InventoryState.loading,
            rx.center(
                rx.text("Opening the store…", color=SECONDARY),
                padding_y="4rem",
                width="100%",
            ),
            rx.grid(
                rx.foreach(InventoryState.catalog_items, _product_card),
                columns=rx.breakpoints(initial="1", sm="2", lg="2", xl="3"),
                spacing="5",
                width="100%",
            ),
        ),
        rx.cond(
            InventoryState.loading,
            rx.fragment(),
            rx.cond(
                InventoryState.visible_count == 0,
                rx.callout(
                    "No instruments match this department or search.",
                    icon="info",
                    color_scheme="gray",
                    width="100%",
                ),
            ),
        ),
        _guarantee(),
        spacing="5",
        width="100%",
        align="start",
        flex="1",
        min_width="0",
    )

    return require_user_view(
        rx.fragment(
            app_shell(
                rx.box(
                    _receipt_overlay(),
                    _confirm_checkout_dialog(),
                    _ambient_auras(),
                    # Page-level two-column layout so the bag stays sticky for the
                    # full scroll height of the catalog (even with few products).
                    rx.flex(
                        catalog_column,
                        rx.box(
                            _cart_panel(),
                            # Narrower bag so Collection cards stay readable.
                            # Not sticky — scrolls with the page so checkout stays reachable.
                            width={"initial": "100%", "md": "16rem", "lg": "17.5rem"},
                            max_width={"initial": "100%", "md": "17.5rem"},
                            flex_shrink="0",
                            align_self="stretch",
                            z_index="20",
                            min_width="0",
                            overflow="visible",
                            order={"initial": "2", "md": "0"},
                        ),
                        direction={"initial": "column", "md": "row"},
                        spacing="4",
                        width="100%",
                        align="start",
                        position="relative",
                        z_index="1",
                    ),
                    width="100%",
                    position="relative",
                ),
                title="User",
                wide=True,
                active_user_section="collection",
            ),
            mobile_chamber_bag_fab(),
        )
    )


def user_history_view() -> rx.Component:
    """Dedicated Purchase History module (header nav)."""
    return require_user_view(
        app_shell(
            rx.box(
                _receipt_overlay(),
                _user_live_sync_ticker(),
                _purchase_history(),
                rx.box(
                    rx.link(
                        rx.button(
                            rx.hstack(
                                rx.icon("arrow-left", size=16),
                                rx.text("Back to Collection"),
                                spacing="2",
                                align="center",
                            ),
                            variant="soft",
                            style={"color": ON_SURFACE},
                        ),
                        href="/user",
                        text_decoration="none",
                    ),
                    margin_top="1.5rem",
                ),
                width="100%",
                position="relative",
            ),
            title="Purchase History",
            wide=True,
            active_user_section="history",
        )
    )
