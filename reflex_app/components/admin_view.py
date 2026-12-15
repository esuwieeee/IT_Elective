"""Admin inventory UI — Opus & Pearl atelier chrome."""

from __future__ import annotations

from typing import Any

import reflex as rx

from reflex_app.admin_sync_state import AdminSyncState
from reflex_app.components.badges import stock_badge
from reflex_app.components.layout import (
    app_shell,
    mobile_scroll_top_fab,
    require_admin_view,
)
from reflex_app.inventory_state import InventoryState
from reflex_app.inventory_store import LOW_STOCK_THRESHOLD, OVERSTOCK_THRESHOLD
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
                        width=["100%", "50%"],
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
                        width=["100%", "50%"],
                        spacing="1",
                    ),
                    width="100%",
                    spacing="3",
                    wrap="wrap",
                ),
                _label("Stock status tag"),
                rx.select.root(
                    rx.select.trigger(placeholder="Stock tag", width="100%"),
                    rx.select.content(
                        rx.select.item("Auto (from quantity)", value="auto"),
                        rx.select.item("In Stock", value="normal"),
                        rx.select.item("Low Stock", value="low_stock"),
                        rx.select.item("Overstock", value="overstock"),
                        rx.select.item("Out of Stock", value="out_of_stock"),
                    ),
                    value=InventoryState.form_stock_tag,
                    on_change=InventoryState.set_form_stock_tag,
                    width="100%",
                ),
                rx.text(
                    f"Auto: Out of Stock at 0, Low Stock ≤ {LOW_STOCK_THRESHOLD}, "
                    f"Overstock ≥ {OVERSTOCK_THRESHOLD}, otherwise In Stock.",
                    size="1",
                    color=ADMIN_MUTED,
                ),
                _label("Product image"),
                rx.text(
                    "Drop or choose a photo — it uploads to Supabase right away. "
                    "Leave blank to auto-match from the name.",
                    size="1",
                    color=ADMIN_MUTED,
                ),
                rx.upload(
                    rx.vstack(
                        rx.icon("image-plus", size=20, color=ADMIN_MUTED),
                        rx.cond(
                            InventoryState.form_uploading,
                            rx.text(
                                "Uploading to Supabase…",
                                size="2",
                                color=ADMIN_INK,
                                font_weight="600",
                            ),
                            rx.text(
                                "Drop image here or click to browse",
                                size="2",
                                color=ADMIN_MUTED,
                            ),
                        ),
                        rx.foreach(
                            rx.selected_files("admin-product-image"),
                            lambda name: rx.text(
                                name,
                                size="2",
                                color=ADMIN_INK,
                                font_weight="600",
                                overflow_wrap="anywhere",
                            ),
                        ),
                        spacing="2",
                        align="center",
                        width="100%",
                    ),
                    id="admin-product-image",
                    accept={
                        "image/png": [".png"],
                        "image/jpeg": [".jpg", ".jpeg"],
                        "image/webp": [".webp"],
                        "image/gif": [".gif"],
                    },
                    max_files=1,
                    multiple=False,
                    # Upload as soon as a file is chosen so the preview replaces any old URL.
                    on_drop=InventoryState.handle_product_image_upload(
                        rx.upload_files(upload_id="admin-product-image")
                    ),
                    width="100%",
                    padding="1rem",
                    border=f"1px dashed {ADMIN_BORDER}",
                    border_radius="0.5rem",
                    background=ADMIN_PANEL,
                ),
                rx.hstack(
                    rx.button(
                        rx.cond(
                            InventoryState.form_uploading,
                            "Uploading…",
                            "Re-upload selected image",
                        ),
                        on_click=InventoryState.handle_product_image_upload(
                            rx.upload_files(upload_id="admin-product-image")
                        ),
                        loading=InventoryState.form_uploading,
                        variant="soft",
                        style={"color": ADMIN_INK},
                    ),
                    rx.button(
                        "Clear image",
                        on_click=[
                            InventoryState.clear_form_image,
                            rx.clear_selected_files("admin-product-image"),
                        ],
                        variant="ghost",
                        style={"color": ADMIN_MUTED},
                    ),
                    spacing="2",
                    width="100%",
                    wrap="wrap",
                ),
                rx.input(
                    value=InventoryState.form_image_url,
                    on_change=InventoryState.set_form_image_url,
                    placeholder="Or paste image URL (Supabase / https…)",
                    width="100%",
                    style={"color": ADMIN_INK, "caret_color": ADMIN_INK},
                ),
                rx.cond(
                    InventoryState.form_image_url != "",
                    rx.box(
                        # Plain <img> so Supabase/public https URLs preview correctly
                        # (rx.image / Next image optimizer often blocks remote hosts).
                        rx.el.img(
                            src=InventoryState.form_image_url,
                            alt="Product preview",
                            style={
                                "width": "100%",
                                "maxHeight": "12rem",
                                "objectFit": "cover",
                                "display": "block",
                                "borderRadius": "0.5rem",
                                "border": f"1px solid {ADMIN_BORDER}",
                                "background": ADMIN_PANEL,
                            },
                        ),
                        width="100%",
                    ),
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
                max_height="70vh",
                overflow_y="auto",
            ),
            rx.hstack(
                rx.dialog.close(
                    rx.button(
                        "Cancel",
                        variant="solid",
                        high_contrast=True,
                        color_scheme="gray",
                        on_click=InventoryState.close_form,
                    ),
                ),
                rx.button(
                    rx.cond(InventoryState.form_saving, "Saving…", "Save"),
                    on_click=InventoryState.save_form,
                    loading=InventoryState.form_saving,
                    disabled=InventoryState.form_saving,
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
                wrap="wrap",
            ),
            max_width="32rem",
            width="100%",
            margin="0.75rem",
            style={"background": ADMIN_ROW, "color": ADMIN_INK},
            class_name="admin-desk mobile-dialog",
        ),
        open=InventoryState.form_open,
        on_open_change=InventoryState.set_form_open,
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
                max_width=["14rem", "20rem", "28rem"],
                min_width="0",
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
                        rx.select.item("Overstock", value="overstock"),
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
        rx.table.cell(
            rx.text(
                order["summary"],
                size="2",
                color=ADMIN_MUTED,
                white_space="pre-line",
                line_height="1.55",
            )
        ),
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
    return rx.vstack(
        rx.hstack(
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
            rx.spacer(),
            rx.text(
                "Last sync ",
                AdminSyncState.last_synced_label,
                size="1",
                color=ADMIN_MUTED,
                font_weight="600",
                white_space="nowrap",
            ),
            width="100%",
            align="center",
        ),
        rx.text(
            AdminSyncState.sync_note,
            size="2",
            color=ADMIN_INK,
            font_weight="500",
            width="100%",
            line_height="1.45",
        ),
        rx.moment(
            interval=1000,
            on_change=AdminSyncState.on_sync_tick.temporal,
            display="none",
        ),
        width="100%",
        align="start",
        spacing="2",
        padding=["0.75rem 0.9rem", "0.85rem 1.15rem"],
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
        min_width=["100%", "8rem"],
        padding=["0.85rem 0.95rem", "0.9rem 1rem"],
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
                        placeholder="Search name, stock qty, price…",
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
                flex=["1 1 100%", "2"],
                min_width=["100%", "12rem"],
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
                flex=["1 1 100%", "1"],
                min_width=["100%", "10rem"],
            ),
            rx.select.root(
                rx.select.trigger(placeholder="Stock", width="100%"),
                rx.select.content(
                    rx.select.item("All stock", value="All"),
                    rx.select.item("In Stock", value="normal"),
                    rx.select.item("Low Stock", value="low_stock"),
                    rx.select.item("Overstock", value="overstock"),
                    rx.select.item("Out of Stock", value="out_of_stock"),
                ),
                value=InventoryState.admin_stock_filter,
                on_change=InventoryState.set_admin_stock_filter,
                size="2",
                width="100%",
                flex=["1 1 calc(50% - 0.4rem)", "1"],
                min_width=["calc(50% - 0.4rem)", "9rem"],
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
                flex=["1 1 calc(50% - 0.4rem)", "1"],
                min_width=["calc(50% - 0.4rem)", "8rem"],
            ),
            rx.button(
                "Clear",
                on_click=InventoryState.clear_admin_filters,
                variant="outline",
                high_contrast=True,
                size="2",
                style={"color": ADMIN_INK, "border_color": ADMIN_BORDER},
                width=["100%", "auto"],
            ),
            width="100%",
            align="center",
            spacing="3",
            wrap="wrap",
            class_name="admin-filters",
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


def _chart_frame(chart: rx.Component) -> rx.Component:
    """Give Recharts a measurable box — width:100% alone collapses on mobile grids."""
    return rx.box(
        chart,
        width="100%",
        min_width="0",
        height="260px",
        overflow="visible",
        class_name="chart-frame",
    )


def _chart_panel(title: str, body: rx.Component) -> rx.Component:
    return rx.vstack(
        rx.text(
            title,
            font_size="0.7rem",
            font_weight="700",
            letter_spacing="0.1em",
            text_transform="uppercase",
            color=ADMIN_MUTED,
        ),
        body,
        spacing="3",
        align="start",
        width="100%",
        height="100%",
        min_width="0",
        padding=["1rem", "1.15rem 1.25rem"],
        border_radius="0.75rem",
        background=ADMIN_ROW,
        border=f"1px solid {ADMIN_BORDER}",
        box_shadow=SHADOW_SOFT,
        class_name="chart-panel",
        overflow="hidden",
    )


def _analytics_charts() -> rx.Component:
    empty = rx.callout(
        "Charts appear after the first sync with stock or checkouts.",
        icon="info",
        color_scheme="gray",
        high_contrast=True,
        width="100%",
    )
    revenue_chart = _chart_frame(
        rx.recharts.line_chart(
            rx.recharts.cartesian_grid(stroke_dasharray="3 3", stroke=ADMIN_BORDER),
            rx.recharts.graphing_tooltip(),
            rx.recharts.x_axis(data_key="day", height=36),
            rx.recharts.y_axis(width=42),
            rx.recharts.line(
                data_key="revenue",
                stroke=ADMIN_ACCENT,
                type_="monotone",
                stroke_width=2,
                dot={"r": 3},
            ),
            data=AdminSyncState.revenue_series,
            width="100%",
            height="100%",
            margin={"top": 8, "right": 4, "left": 4, "bottom": 4},
        ),
    )
    units_chart = _chart_frame(
        rx.recharts.bar_chart(
            rx.recharts.cartesian_grid(stroke_dasharray="3 3", stroke=ADMIN_BORDER),
            rx.recharts.graphing_tooltip(),
            rx.recharts.x_axis(
                data_key="department",
                height=56,
                interval=0,
                angle=-20,
                text_anchor="end",
            ),
            rx.recharts.y_axis(width=28),
            rx.recharts.bar(
                rx.foreach(
                    AdminSyncState.units_by_dept,
                    lambda row: rx.recharts.cell(fill=row["fill"]),
                ),
                data_key="units",
                radius=4,
            ),
            data=AdminSyncState.units_by_dept,
            width="100%",
            height="100%",
            margin={"top": 8, "right": 4, "left": 0, "bottom": 28},
        )
    )
    stock_pie = _chart_frame(
        rx.recharts.pie_chart(
            rx.recharts.pie(
                rx.foreach(
                    AdminSyncState.stock_status_series,
                    lambda row: rx.recharts.cell(fill=row["fill"]),
                ),
                data=AdminSyncState.stock_status_series,
                data_key="count",
                name_key="status",
                cx="50%",
                cy="45%",
                outer_radius=70,
                label=True,
                padding_angle=2,
                stroke="#ffffff",
                custom_attrs={"strokeWidth": 2},
            ),
            rx.recharts.graphing_tooltip(),
            rx.recharts.legend(),
            width="100%",
            height="100%",
        )
    )
    stock_bars = _chart_frame(
        rx.recharts.bar_chart(
            rx.recharts.cartesian_grid(stroke_dasharray="3 3", stroke=ADMIN_BORDER),
            rx.recharts.graphing_tooltip(),
            rx.recharts.x_axis(
                data_key="department",
                height=56,
                interval=0,
                angle=-20,
                text_anchor="end",
            ),
            rx.recharts.y_axis(width=36),
            rx.recharts.bar(
                rx.foreach(
                    AdminSyncState.stock_by_dept,
                    lambda row: rx.recharts.cell(fill=row["fill"]),
                ),
                data_key="stock",
                radius=4,
            ),
            data=AdminSyncState.stock_by_dept,
            width="100%",
            height="100%",
            margin={"top": 8, "right": 4, "left": 0, "bottom": 28},
        )
    )
    return rx.vstack(
        rx.hstack(
            rx.vstack(
                rx.text(
                    "Live analytics",
                    font_size="0.7rem",
                    font_weight="700",
                    letter_spacing="0.14em",
                    text_transform="uppercase",
                    color=ADMIN_ACCENT,
                ),
                rx.heading(
                    "Sales & stock charts",
                    font_family=FONT_DISPLAY,
                    font_size="1.35rem",
                    font_weight="600",
                    color=ADMIN_INK,
                ),
                spacing="1",
                align="start",
            ),
            rx.spacer(),
            rx.cond(
                AdminSyncState.charts_loading,
                rx.badge(
                    "Updating…",
                    variant="solid",
                    high_contrast=True,
                    color_scheme="gray",
                ),
            ),
            width="100%",
            align="center",
        ),
        rx.text(
            "Revenue by day, units by department, and current stock mix — refreshed with live sync.",
            size="2",
            color=ADMIN_MUTED,
        ),
        rx.cond(
            AdminSyncState.has_any_chart,
            rx.grid(
                _chart_panel(
                    "Revenue by day (₱)",
                    rx.cond(AdminSyncState.has_revenue_chart, revenue_chart, empty),
                ),
                _chart_panel(
                    "Units sold by department",
                    rx.cond(AdminSyncState.has_units_chart, units_chart, empty),
                ),
                _chart_panel(
                    "Stock status mix",
                    rx.cond(AdminSyncState.has_stock_status_chart, stock_pie, empty),
                ),
                _chart_panel(
                    "Units on hand by department",
                    rx.cond(AdminSyncState.has_stock_dept_chart, stock_bars, empty),
                ),
                columns=rx.breakpoints(initial="1", md="2"),
                gap="1.25rem",
                width="100%",
                min_width="0",
                class_name="charts-grid",
            ),
            empty,
        ),
        spacing="3",
        width="100%",
        align="start",
        padding_top="1",
        padding_bottom="1",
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
        _analytics_charts(),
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
                        size="1",
                    ),
                    width="100%",
                    overflow_x="auto",
                    WebkitOverflowScrolling="touch",
                    class_name="mobile-scroll-x",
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
    return require_admin_view(
        rx.fragment(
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
                                font_size=["1.75rem", "2.1rem", "2.5rem"],
                                font_weight="600",
                                color=ADMIN_INK,
                            ),
                            rx.text(
                                "Create, edit, archive, and tag stock. "
                                "Checkout deductions sync live into this dashboard.",
                                color=ADMIN_MUTED,
                                font_size=["0.9rem", "0.95rem", "1rem"],
                            ),
                            align="start",
                            spacing="2",
                            min_width="0",
                            flex="1",
                        ),
                        rx.spacer(),
                        rx.button(
                            "Add product",
                            on_click=InventoryState.open_create,
                            width=["100%", "auto"],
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
                        wrap="wrap",
                        width="100%",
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
                                        size="1",
                                    ),
                                    width="100%",
                                    overflow_x="auto",
                                    WebkitOverflowScrolling="touch",
                                    class_name="mobile-scroll-x",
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
        mobile_scroll_top_fab(),
        )
    )
