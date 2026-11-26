"""Shared visual badges — atelier palette."""

from __future__ import annotations

import reflex as rx


def stock_badge(item: dict, *, solid: bool = False) -> rx.Component:
    """Stock status chip. Use solid=True on the Admin desk for stronger contrast."""
    return rx.badge(
        item["tag_label"],
        color_scheme=rx.match(
            item["effective_tag"],
            ("out_of_stock", "red"),
            ("low_stock", "amber"),
            ("normal", "grass"),
            "gray",
        ),
        variant="solid" if solid else "soft",
        high_contrast=solid,
        style={
            "text_transform": "uppercase",
            "letter_spacing": "0.06em",
            "font_size": "0.65rem",
            "font_weight": "700",
        },
    )
