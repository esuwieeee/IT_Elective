"""Shared layout chrome (rx.Component only)."""

from __future__ import annotations

import reflex as rx

from reflex_app.auth import AuthState


def app_shell(*children: rx.Component, title: str, wide: bool = False) -> rx.Component:
    # Full-bleed content: use the whole viewport width (no centered narrow column).
    _ = wide  # kept for call-site compatibility
    return rx.box(
        rx.color_mode.button(position="top-right"),
        rx.box(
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
                    rx.button(
                        "Log out",
                        on_click=AuthState.logout,
                        variant="ghost",
                        size="2",
                    ),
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
            width="100%",
            max_width="100%",
            padding_x={"initial": "1rem", "md": "1.5rem", "lg": "2rem"},
            padding_bottom="4rem",
        ),
        width="100%",
        min_height="100vh",
        background=(
            f"linear-gradient(165deg, {rx.color('gray', 2)} 0%, "
            f"{rx.color('accent', 2)} 100%)"
        ),
    )


def login_view() -> rx.Component:
    role_toggle = rx.hstack(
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
                    role_toggle,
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
