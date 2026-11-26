"""Shared visual badges — atelier palette."""

from __future__ import annotations

import reflex as rx


def stock_badge(item: dict) -> rx.Component:
    return rx.badge(
        item["tag_label"],
        color_scheme=rx.match(
            item["effective_tag"],
            ("low_stock", "amber"),
            ("overstock", "orange"),
            ("normal", "grass"),
            "gray",
        ),
        variant="soft",
        style={
            "text_transform": "uppercase",
            "letter_spacing": "0.06em",
            "font_size": "0.65rem",
            "font_weight": "700",
        },
    )
