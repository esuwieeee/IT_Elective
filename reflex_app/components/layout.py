"""Opus & Pearl shared chrome — pure Reflex UI."""

from __future__ import annotations

import reflex as rx

from reflex_app.auth import AuthState
from reflex_app.cart_state import CartState
from reflex_app.theme import (
    ADMIN_ACCENT,
    ADMIN_INK,
    ADMIN_MUTED,
    FONT_BODY,
    FONT_DISPLAY,
    INVERSE_SURFACE,
    ON_PRIMARY,
    ON_SURFACE,
    ON_SURFACE_VARIANT,
    PRIMARY,
    PRIMARY_CONTAINER,
    PRIMARY_FIXED,
    SECONDARY,
    SHADOW_HEADER,
    SURFACE,
    SURFACE_LOW,
    SURFACE_LOWEST,
)


def _brand_mark() -> rx.Component:
    return rx.hstack(
        rx.center(
            rx.icon("gem", size=18, color=ON_PRIMARY),
            width="2rem",
            height="2rem",
            border_radius="999px",
            background=PRIMARY,
            flex_shrink="0",
        ),
        rx.vstack(
            rx.text(
                "Opus & Pearl",
                font_family=FONT_DISPLAY,
                font_size="1.25rem",
                font_weight="600",
                line_height="1.1",
                color=ON_SURFACE,
            ),
            rx.text(
                "ATELIER & INSTRUMENTS",
                font_size="0.625rem",
                font_weight="700",
                letter_spacing="0.14em",
                color=PRIMARY,
            ),
            spacing="0",
            align="start",
        ),
        spacing="3",
        align="center",
    )


def atelier_header(*, show_cart: bool = False) -> rx.Component:
    cart_btn = rx.cond(
        show_cart,
        rx.box(
            rx.icon("shopping-bag", size=20, color=ON_SURFACE_VARIANT),
            rx.cond(
                CartState.cart_count > 0,
                rx.center(
                    rx.text(CartState.cart_count, font_size="0.625rem", font_weight="700"),
                    position="absolute",
                    top="-0.25rem",
                    right="-0.25rem",
                    width="1rem",
                    height="1rem",
                    border_radius="999px",
                    background=PRIMARY_CONTAINER,
                    color=ON_SURFACE,
                ),
            ),
            position="relative",
            padding="0.35rem",
        ),
        rx.fragment(),
    )

    return rx.box(
        rx.hstack(
            _brand_mark(),
            rx.spacer(),
            rx.hstack(
                rx.cond(
                    AuthState.is_admin,
                    rx.badge(
                        "Atelier Admin",
                        variant="solid",
                        style={
                            "background": ADMIN_ACCENT,
                            "color": "#fff8e0",
                            "text_transform": "uppercase",
                            "letter_spacing": "0.08em",
                            "font_size": "0.65rem",
                            "font_weight": "700",
                        },
                    ),
                    rx.badge(
                        "Store Guest",
                        variant="soft",
                        style={
                            "background": SURFACE_LOW,
                            "color": ON_SURFACE_VARIANT,
                            "text_transform": "uppercase",
                            "letter_spacing": "0.08em",
                            "font_size": "0.65rem",
                            "font_weight": "700",
                        },
                    ),
                ),
                cart_btn,
                rx.text(
                    AuthState.auth_name,
                    font_size="0.85rem",
                    color=rx.cond(AuthState.is_admin, ADMIN_INK, SECONDARY),
                    font_weight=rx.cond(AuthState.is_admin, "600", "500"),
                    display=["none", "none", "block"],
                ),
                rx.button(
                    "Log out",
                    on_click=AuthState.logout,
                    variant="ghost",
                    size="2",
                    style={
                        "color": rx.cond(AuthState.is_admin, ADMIN_INK, ON_SURFACE_VARIANT),
                        "font_weight": "700",
                    },
                ),
                spacing="3",
                align="center",
            ),
            width="100%",
            align="center",
            height="5rem",
            padding_x=["1.5rem", "1.5rem", "3rem", "5rem"],
        ),
        position="sticky",
        top="0",
        z_index="40",
        width="100%",
        background="rgba(249,249,252,0.92)",
        backdrop_filter="blur(16px)",
        box_shadow=SHADOW_HEADER,
        border_bottom=f"1px solid rgba(208,197,175,0.35)",
    )


def app_shell(*children: rx.Component, title: str = "", wide: bool = False) -> rx.Component:
    _ = (title, wide)
    return rx.box(
        atelier_header(show_cart=AuthState.is_user),
        rx.box(
            *children,
            width="100%",
            padding_x=["1.5rem", "1.5rem", "3rem", "5rem"],
            padding_y="2rem",
            padding_bottom="4rem",
        ),
        width="100%",
        min_height="100vh",
        background=SURFACE,
        font_family=FONT_BODY,
        color=ON_SURFACE,
        position="relative",
        overflow_x="hidden",
    )


def login_view() -> rx.Component:
    return rx.box(
        # Ambient gold auras
        rx.box(
            position="absolute",
            top="-8rem",
            left="15%",
            width="28rem",
            height="28rem",
            border_radius="999px",
            background="radial-gradient(circle, rgba(255,224,136,0.35), transparent 70%)",
            filter="blur(40px)",
            pointer_events="none",
        ),
        rx.box(
            position="absolute",
            top="10rem",
            right="5%",
            width="24rem",
            height="24rem",
            border_radius="999px",
            background="radial-gradient(circle, rgba(251,222,187,0.45), transparent 70%)",
            filter="blur(48px)",
            pointer_events="none",
        ),
        rx.center(
            rx.vstack(
                _brand_mark(),
                rx.vstack(
                    rx.text(
                        "Private Store Access",
                        font_size="0.75rem",
                        font_weight="700",
                        letter_spacing="0.18em",
                        text_transform="uppercase",
                        color=PRIMARY,
                    ),
                    rx.heading(
                        "Enter the Chamber",
                        font_family=FONT_DISPLAY,
                        font_size=["2rem", "2.5rem"],
                        font_weight="500",
                        color=ON_SURFACE,
                        line_height="1.15",
                    ),
                    rx.text(
                        "Sign in with your atelier credentials to open the store.",
                        color=ON_SURFACE_VARIANT,
                        font_size="0.95rem",
                        line_height="1.6",
                    ),
                    spacing="2",
                    width="100%",
                    align="start",
                ),
                rx.form(
                    rx.vstack(
                        rx.text(
                            "Username",
                            font_size="0.7rem",
                            font_weight="700",
                            letter_spacing="0.08em",
                            text_transform="uppercase",
                            color=SECONDARY,
                        ),
                        rx.box(
                            rx.input(
                                name="username",
                                placeholder="username",
                                value=AuthState.username,
                                on_change=AuthState.set_username,
                                width="100%",
                                size="3",
                                auto_complete="username",
                                class_name="login-field",
                                style={
                                    "background": SURFACE_LOWEST,
                                    "border_color": "#d0c5af",
                                    "color": "#1a1c1e",
                                    "caret_color": "#1a1c1e",
                                },
                            ),
                            width="100%",
                            class_name="login-field",
                        ),
                        rx.text(
                            "Password",
                            font_size="0.7rem",
                            font_weight="700",
                            letter_spacing="0.08em",
                            text_transform="uppercase",
                            color=SECONDARY,
                        ),
                        rx.box(
                            rx.input(
                                name="password",
                                type="password",
                                placeholder="••••••••",
                                value=AuthState.password,
                                on_change=AuthState.set_password,
                                width="100%",
                                size="3",
                                auto_complete="current-password",
                                class_name="login-field",
                                style={
                                    "background": SURFACE_LOWEST,
                                    "border_color": "#d0c5af",
                                    "color": "#1a1c1e",
                                    "caret_color": "#1a1c1e",
                                },
                            ),
                            width="100%",
                            class_name="login-field",
                        ),
                        rx.cond(
                            AuthState.error != "",
                            rx.callout(
                                AuthState.error,
                                icon="triangle_alert",
                                color_scheme="red",
                                width="100%",
                                size="1",
                            ),
                        ),
                        rx.button(
                            rx.cond(AuthState.loading, "Opening store…", "Enter store"),
                            type="submit",
                            loading=AuthState.loading,
                            width="100%",
                            size="3",
                            style={
                                "background": INVERSE_SURFACE,
                                "color": PRIMARY_FIXED,
                                "text_transform": "uppercase",
                                "letter_spacing": "0.12em",
                                "font_weight": "700",
                                "font_size": "0.75rem",
                                "border_radius": "0.25rem",
                                "height": "3rem",
                            },
                        ),
                        spacing="3",
                        width="100%",
                    ),
                    on_submit=AuthState.login,
                    width="100%",
                    reset_on_submit=False,
                ),
                spacing="5",
                width="100%",
                max_width="26rem",
                padding="2rem",
                border_radius="0.75rem",
                background="rgba(255,255,255,0.88)",
                backdrop_filter="blur(18px)",
                box_shadow=SHADOW_HEADER,
                border="1px solid rgba(208,197,175,0.45)",
            ),
            min_height="100vh",
            padding="1.5rem",
            position="relative",
            z_index="1",
        ),
        width="100%",
        min_height="100vh",
        background=SURFACE,
        font_family=FONT_BODY,
        position="relative",
        overflow="hidden",
    )
