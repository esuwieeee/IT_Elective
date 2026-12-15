"""Shared visual badges — atelier palette."""

from __future__ import annotations

import reflex as rx


def stock_badge(item: dict, *, solid: bool = False) -> rx.Component:
    """Stock status chip. Use solid=True (default on photos) for stronger contrast."""
    return rx.badge(
        item["tag_label"],
        color_scheme=rx.match(
            item["effective_tag"],
            ("out_of_stock", "red"),
            ("low_stock", "amber"),
            ("overstock", "blue"),
            ("normal", "grass"),
            "gray",
        ),
        variant="solid" if solid else "soft",
        high_contrast=True,
        style={
            "text_transform": "uppercase",
            "letter_spacing": "0.06em",
            "font_size": "0.7rem",
            "font_weight": "800",
            "box_shadow": "0 2px 8px rgba(0,0,0,0.35)",
        },
    )


def stock_badge_on_image(item: dict) -> rx.Component:
    """High-contrast stock tag over product photos (dark plate so it never blends in)."""
    return rx.box(
        stock_badge(item, solid=True),
        padding="0.35rem 0.45rem",
        border_radius="0.4rem",
        background="rgba(18, 16, 12, 0.78)",
        border="1px solid rgba(255, 248, 224, 0.35)",
        backdrop_filter="blur(6px)",
        box_shadow="0 4px 14px rgba(0,0,0,0.45)",
    )
