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
                font_size=["1.05rem", "1.15rem", "1.25rem"],
                font_weight="600",
                line_height="1.1",
                color=ON_SURFACE,
                white_space="nowrap",
                overflow="hidden",
                text_overflow="ellipsis",
                max_width="100%",
            ),
            rx.text(
                "ATELIER & INSTRUMENTS",
                font_size=["0.55rem", "0.6rem", "0.625rem"],
                font_weight="700",
                letter_spacing=["0.08em", "0.12em", "0.14em"],
                color=PRIMARY,
                white_space="nowrap",
                overflow="hidden",
                text_overflow="ellipsis",
                max_width="100%",
                class_name="brand-tagline",
            ),
            spacing="0",
            align="start",
            min_width="0",
            overflow="hidden",
            flex="1",
        ),
        spacing="2",
        align="center",
        min_width="0",
        width="100%",
        overflow="hidden",
        class_name="brand-mark",
    )


def _user_nav_link(label: str, href: str, *, active: bool = False) -> rx.Component:
    return rx.link(
        rx.text(
            label,
            font_size="0.7rem",
            font_weight="700",
            letter_spacing="0.1em",
            text_transform="uppercase",
            color=rx.cond(active, PRIMARY, ON_SURFACE_VARIANT),
            border_bottom=rx.cond(
                active,
                f"2px solid {PRIMARY_CONTAINER}",
                "2px solid transparent",
            ),
            padding_bottom="0.2rem",
        ),
        href=href,
        text_decoration="none",
        _hover={"opacity": "0.85"},
    )


def atelier_header(
    *,
    show_cart: bool = False,
    active_user_section: str = "",
) -> rx.Component:
    user_nav = rx.cond(
        show_cart,
        rx.hstack(
            _user_nav_link(
                "Collection",
                "/user",
                active=active_user_section == "collection",
            ),
            _user_nav_link(
                "Purchase History",
                "/user/history",
                active=active_user_section == "history",
            ),
            spacing="5",
            align="center",
            display=["none", "none", "flex"],
        ),
        rx.fragment(),
    )

    cart_btn = rx.cond(
        show_cart,
        rx.link(
            rx.box(
                rx.icon("shopping-bag", size=20, color=ON_SURFACE_VARIANT),
                rx.cond(
                    CartState.cart_count > 0,
                    rx.center(
                        rx.text(
                            CartState.cart_count,
                            font_size="0.625rem",
                            font_weight="700",
                        ),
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
            href="/user#chamber-bag",
            text_decoration="none",
            title="Chamber Bag",
        ),
        rx.fragment(),
    )

    role_badge = rx.cond(
        AuthState.is_admin,
        rx.badge(
            "Admin",
            variant="solid",
            class_name="header-role-badge",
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
            "Guest",
            variant="soft",
            class_name="header-role-badge header-guest-badge",
            style={
                "background": SURFACE_LOW,
                "color": ON_SURFACE_VARIANT,
                "text_transform": "uppercase",
                "letter_spacing": "0.08em",
                "font_size": "0.65rem",
                "font_weight": "700",
            },
        ),
    )

    return rx.box(
        rx.hstack(
            rx.link(
                _brand_mark(),
                href="/",
                text_decoration="none",
                min_width="0",
                flex="1",
                overflow="hidden",
                class_name="header-brand-link",
            ),
            user_nav,
            rx.hstack(
                role_badge,
                # Mobile nav shortcuts
                rx.cond(
                    show_cart,
                    rx.hstack(
                        rx.link(
                            "History",
                            href="/user/history",
                            font_size="0.7rem",
                            font_weight="700",
                            color=PRIMARY,
                            display=["inline", "inline", "none"],
                            white_space="nowrap",
                        ),
                        spacing="2",
                    ),
                    rx.fragment(),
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
                    class_name="header-logout",
                    style={
                        "color": rx.cond(AuthState.is_admin, ADMIN_INK, ON_SURFACE_VARIANT),
                        "font_weight": "700",
                        "padding_left": "0.5rem",
                        "padding_right": "0.5rem",
                    },
                ),
                spacing="2",
                align="center",
                flex_shrink="0",
                class_name="header-actions",
            ),
            width="100%",
            align="center",
            min_height=["4.25rem", "4.5rem", "5rem"],
            padding_x=["1rem", "1.25rem", "3rem", "5rem"],
            padding_y=["0.65rem", "0.75rem", "0"],
            gap="0.75rem",
            class_name="header-row",
        ),
        position="sticky",
        top="0",
        z_index="40",
        width="100%",
        background="rgba(249,249,252,0.92)",
        backdrop_filter="blur(16px)",
        box_shadow=SHADOW_HEADER,
        border_bottom="1px solid rgba(208,197,175,0.35)",
        class_name="atelier-header",
    )


def mobile_scroll_top_fab() -> rx.Component:
    """Mobile-only FAB: jump back to the top of the page (hidden on desktop via CSS)."""
    return rx.box(
        rx.icon_button(
            rx.icon("arrow-up", size=20),
            on_click=rx.call_script(
                "window.scrollTo({ top: 0, behavior: 'smooth' })"
            ),
            size="3",
            high_contrast=True,
            variant="solid",
            title="Back to top",
            aria_label="Back to top",
            style={
                "background": INVERSE_SURFACE,
                "color": PRIMARY_FIXED,
                "border_radius": "999px",
                "width": "3.25rem",
                "height": "3.25rem",
                "box_shadow": "0 10px 28px rgba(30,32,34,0.22)",
            },
        ),
        class_name="mobile-fab mobile-fab-top",
    )


_FAB_BTN_STYLE = {
    "background": INVERSE_SURFACE,
    "color": PRIMARY_FIXED,
    "border_radius": "999px",
    "width": "3.25rem",
    "height": "3.25rem",
    "box_shadow": "0 10px 28px rgba(30,32,34,0.22)",
}

# Client-side observer: swaps bag ↔ top FAB on mobile only (no desktop effect).
_CHAMBER_FAB_OBSERVER_JS = """
(() => {
  if (window.__opusUserFabObs) return;
  window.__opusUserFabObs = true;
  let atChamber = false;
  let ticking = false;

  const sync = () => {
    ticking = false;
    const wrap = document.getElementById("mobile-user-fab");
    const bag = document.getElementById("chamber-bag");
    if (!wrap) return;
    if (!bag) {
      atChamber = false;
      wrap.classList.remove("is-at-chamber");
      return;
    }
    const r = bag.getBoundingClientRect();
    const vh = window.innerHeight || 1;
    if (!atChamber) {
      atChamber = r.top < vh * 0.58 && r.bottom > vh * 0.22;
    } else {
      // Hysteresis: stay on "back to top" until bag leaves the main viewport.
      atChamber = !(r.top > vh * 0.72 || r.bottom < vh * 0.12);
    }
    wrap.classList.toggle("is-at-chamber", atChamber);
  };

  const requestSync = () => {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(sync);
  };

  window.addEventListener("scroll", requestSync, { passive: true });
  window.addEventListener("resize", requestSync, { passive: true });
  document.addEventListener("visibilitychange", requestSync);
  setTimeout(sync, 80);
  setTimeout(sync, 400);

  const bag = document.getElementById("chamber-bag");
  if (bag && "IntersectionObserver" in window) {
    new IntersectionObserver(requestSync, {
      threshold: [0, 0.15, 0.35, 0.55, 0.75],
    }).observe(bag);
  }
})();
"""


def mobile_chamber_bag_fab() -> rx.Component:
    """Mobile-only dual FAB: Chamber Bag while shopping, ↑ when viewing the bag."""
    bag_btn = rx.box(
        rx.icon_button(
            rx.icon("shopping-bag", size=20),
            on_click=rx.scroll_to("chamber-bag"),
            size="3",
            high_contrast=True,
            variant="solid",
            title="Open Chamber Bag",
            aria_label="Open Chamber Bag",
            style=_FAB_BTN_STYLE,
        ),
        rx.cond(
            CartState.cart_count > 0,
            rx.center(
                rx.text(
                    CartState.cart_count,
                    font_size="0.65rem",
                    font_weight="700",
                    color=ON_SURFACE,
                ),
                position="absolute",
                top="-0.2rem",
                right="-0.2rem",
                min_width="1.15rem",
                height="1.15rem",
                padding_x="0.25rem",
                border_radius="999px",
                background=PRIMARY_CONTAINER,
                z_index="1",
                pointer_events="none",
            ),
        ),
        position="relative",
        class_name="fab-mode-bag",
    )
    top_btn = rx.box(
        rx.icon_button(
            rx.icon("arrow-up", size=20),
            on_click=rx.call_script(
                "window.scrollTo({ top: 0, behavior: 'smooth' })"
            ),
            size="3",
            high_contrast=True,
            variant="solid",
            title="Back to top",
            aria_label="Back to top",
            style=_FAB_BTN_STYLE,
        ),
        class_name="fab-mode-top",
    )
    return rx.fragment(
        rx.box(
            bag_btn,
            top_btn,
            id="mobile-user-fab",
            class_name="mobile-fab mobile-fab-user",
            on_mount=rx.call_script(_CHAMBER_FAB_OBSERVER_JS),
        ),
        rx.script(_CHAMBER_FAB_OBSERVER_JS),
    )


def app_shell(
    *children: rx.Component,
    title: str = "",
    wide: bool = False,
    active_user_section: str = "",
) -> rx.Component:
    _ = (title, wide)
    return rx.box(
        rx.box(id="page-top", height="0", width="0", overflow="hidden"),
        atelier_header(
            show_cart=AuthState.is_user,
            active_user_section=active_user_section,
        ),
        rx.box(
            *children,
            width="100%",
            max_width="100%",
            padding_x=["1rem", "1.25rem", "3rem", "5rem"],
            padding_y=["1.25rem", "1.5rem", "2rem"],
            padding_bottom=["3rem", "3.5rem", "4rem"],
            overflow_x="hidden",
        ),
        width="100%",
        max_width="100vw",
        min_height="100vh",
        background=SURFACE,
        font_family=FONT_BODY,
        color=ON_SURFACE,
        position="relative",
        overflow_x="hidden",
        class_name="app-shell",
    )


def _signing_in_placeholder() -> rx.Component:
    return rx.center(
        rx.vstack(
            rx.text("Sign in required…", color=ON_SURFACE_VARIANT),
            rx.button(
                "Go to login",
                on_click=rx.redirect("/login"),
                style={
                    "background": INVERSE_SURFACE,
                    "color": PRIMARY_FIXED,
                    "text_transform": "uppercase",
                    "letter_spacing": "0.08em",
                    "font_weight": "700",
                    "font_size": "0.7rem",
                },
            ),
            spacing="4",
            align="center",
        ),
        min_height="100vh",
        width="100%",
        background=SURFACE,
        on_mount=AuthState.require_login,
    )


def require_admin_view(content: rx.Component) -> rx.Component:
    """Render Admin UI only when an Admin session is present."""
    return rx.cond(AuthState.is_admin, content, _signing_in_placeholder())


def require_user_view(content: rx.Component) -> rx.Component:
    """Render User UI only when a User session is present."""
    return rx.cond(AuthState.is_user, content, _signing_in_placeholder())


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
                            "Account type",
                            font_size="0.7rem",
                            font_weight="700",
                            letter_spacing="0.08em",
                            text_transform="uppercase",
                            color=SECONDARY,
                        ),
                        rx.hstack(
                            rx.button(
                                "User",
                                type="button",
                                flex="1",
                                size="2",
                                on_click=AuthState.set_login_role("user"),
                                style=rx.cond(
                                    AuthState.login_role == "user",
                                    {
                                        "background": INVERSE_SURFACE,
                                        "color": PRIMARY_FIXED,
                                        "text_transform": "uppercase",
                                        "letter_spacing": "0.1em",
                                        "font_weight": "700",
                                        "font_size": "0.7rem",
                                    },
                                    {
                                        "background": SURFACE_LOW,
                                        "color": ON_SURFACE_VARIANT,
                                        "text_transform": "uppercase",
                                        "letter_spacing": "0.1em",
                                        "font_weight": "700",
                                        "font_size": "0.7rem",
                                    },
                                ),
                            ),
                            rx.button(
                                "Admin",
                                type="button",
                                flex="1",
                                size="2",
                                on_click=AuthState.set_login_role("admin"),
                                style=rx.cond(
                                    AuthState.login_role == "admin",
                                    {
                                        "background": INVERSE_SURFACE,
                                        "color": PRIMARY_FIXED,
                                        "text_transform": "uppercase",
                                        "letter_spacing": "0.1em",
                                        "font_weight": "700",
                                        "font_size": "0.7rem",
                                    },
                                    {
                                        "background": SURFACE_LOW,
                                        "color": ON_SURFACE_VARIANT,
                                        "text_transform": "uppercase",
                                        "letter_spacing": "0.1em",
                                        "font_weight": "700",
                                        "font_size": "0.7rem",
                                    },
                                ),
                            ),
                            width="100%",
                            spacing="2",
                        ),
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
                                placeholder="password",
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
                padding=["1.25rem", "1.5rem", "2rem"],
                border_radius="0.75rem",
                background="rgba(255,255,255,0.88)",
                backdrop_filter="blur(18px)",
                box_shadow=SHADOW_HEADER,
                border="1px solid rgba(208,197,175,0.45)",
            ),
            min_height="100vh",
            width="100%",
            padding=["1rem", "1.25rem", "1.5rem"],
            position="relative",
            z_index="1",
        ),
        width="100%",
        min_height="100vh",
        background=SURFACE,
        font_family=FONT_BODY,
        position="relative",
        overflow_x="hidden",
        overflow_y="auto",
        on_mount=AuthState.clear_error,
    )
