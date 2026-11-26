"""Shared visual badges."""

from __future__ import annotations

import reflex as rx


def stock_badge(item: dict) -> rx.Component:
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
