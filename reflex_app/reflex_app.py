"""Reflex app: dual login (Admin / User) + instruments demo."""

from __future__ import annotations

import reflex as rx
from postgrest import APIError

from reflex_app.auth import AuthState
from reflex_app.supabase_client import credentials_configured, get_supabase

_DEMO_INSTRUMENTS = [
    {"id": 1, "name": "violin"},
    {"id": 2, "name": "viola"},
    {"id": 3, "name": "cello"},
]


class InstrumentsState(rx.State):
    """Loads instruments from Supabase (or demo data when env is unset)."""

    instruments: list[dict] = []
    error: str = ""
    status: str = "Loading…"
    using_demo_data: bool = False

    @rx.event
    async def load_instruments(self):
        self.error = ""
        self.using_demo_data = False

        if not credentials_configured():
            self.instruments = list(_DEMO_INSTRUMENTS)
            self.using_demo_data = True
            self.status = (
                "Demo data — add SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY "
                "to .env, then restart."
            )
            return

        try:
            supabase = await get_supabase()
            response = await supabase.table("instruments").select("*").execute()
        except APIError as error:
            self.error = f"Error loading instruments: {error.message}"
            self.status = "Failed to load from Supabase"
            self.instruments = []
            return
        except Exception as error:  # noqa: BLE001
            self.error = f"Could not reach Supabase: {error}"
            self.status = "Failed to load from Supabase"
            self.instruments = []
            return

        self.instruments = response.data or []
        count = len(self.instruments)
        self.status = f"Loaded {count} instrument{'s' if count != 1 else ''} from Supabase"


def _shell(*children, title: str) -> rx.Component:
    return rx.box(
        rx.color_mode.button(position="top-right"),
        rx.container(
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
                    rx.button("Log out", on_click=AuthState.logout, variant="ghost", size="2"),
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
            max_width="48rem",
            padding_bottom="4rem",
        ),
        min_height="100vh",
        background=f"linear-gradient(165deg, {rx.color('gray', 2)} 0%, {rx.color('accent', 2)} 100%)",
    )


def _role_toggle() -> rx.Component:
    return rx.hstack(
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


def login_page() -> rx.Component:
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
                    _role_toggle(),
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
                    AuthState.error,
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
                rx.callout(
                    rx.vstack(
                        rx.text("Demo accounts (local / no Supabase users yet)", weight="bold", size="2"),
                        rx.text("Admin — admin@example.com / admin123", size="2"),
                        rx.text("User — user@example.com / user123", size="2"),
                        spacing="1",
                        align="start",
                    ),
                    icon="info",
                    color_scheme="gray",
                    width="100%",
                    size="1",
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
        background=f"radial-gradient(ellipse at top, {rx.color('accent', 3)}, {rx.color('gray', 2)} 55%)",
        min_height="100vh",
    )


def admin_page() -> rx.Component:
    return _shell(
        rx.vstack(
            rx.heading("Admin dashboard", size="7"),
            rx.text(
                "You are signed in as an Admin. Manage inventory and review user activity from here.",
                color=rx.color("gray", 11),
            ),
            rx.hstack(
                rx.link(
                    rx.button("View instruments", size="3"),
                    href="/instruments",
                ),
                spacing="3",
            ),
            rx.box(
                rx.vstack(
                    rx.text("Admin capabilities", weight="bold"),
                    rx.text("• Full access to instruments data"),
                    rx.text("• Role-gated routes (User cannot open /admin)"),
                    rx.text("• Session kept in browser cookies for 7 days"),
                    align="start",
                    spacing="2",
                ),
                padding="1.25rem",
                border_radius="10px",
                background=rx.color("gray", 1),
                border=f"1px solid {rx.color('gray', 5)}",
                width="100%",
            ),
            spacing="5",
            width="100%",
            align="start",
        ),
        title="Admin",
    )


def user_page() -> rx.Component:
    return _shell(
        rx.vstack(
            rx.heading("User home", size="7"),
            rx.text(
                "You are signed in as a User. Browse instruments; admin-only tools stay hidden.",
                color=rx.color("gray", 11),
            ),
            rx.link(rx.button("Browse instruments", size="3"), href="/instruments"),
            rx.box(
                rx.vstack(
                    rx.text("User capabilities", weight="bold"),
                    rx.text("• Read instruments list"),
                    rx.text("• Cannot open the Admin dashboard"),
                    rx.text("• Same cookie session model as Admin"),
                    align="start",
                    spacing="2",
                ),
                padding="1.25rem",
                border_radius="10px",
                background=rx.color("gray", 1),
                border=f"1px solid {rx.color('gray', 5)}",
                width="100%",
            ),
            spacing="5",
            width="100%",
            align="start",
        ),
        title="User",
    )


def instruments_page() -> rx.Component:
    return _shell(
        rx.vstack(
            rx.heading("Instruments", size="7"),
            rx.text(
                "Pure Python Reflex UI reading from a Supabase Postgres table.",
                size="3",
                color=rx.color("gray", 11),
            ),
            rx.cond(
                InstrumentsState.using_demo_data,
                rx.callout(
                    InstrumentsState.status,
                    icon="info",
                    color_scheme="amber",
                    width="100%",
                ),
                rx.text(InstrumentsState.status, size="2", color=rx.color("gray", 10)),
            ),
            rx.cond(
                InstrumentsState.error,
                rx.callout(
                    InstrumentsState.error,
                    icon="triangle_alert",
                    color_scheme="red",
                    width="100%",
                ),
                rx.vstack(
                    rx.foreach(
                        InstrumentsState.instruments,
                        lambda instrument: rx.hstack(
                            rx.badge(instrument["id"], variant="soft"),
                            rx.text(instrument["name"], size="5", weight="medium"),
                            spacing="3",
                            align="center",
                            padding_y="2",
                            border_bottom=f"1px solid {rx.color('gray', 4)}",
                            width="100%",
                        ),
                    ),
                    rx.cond(
                        InstrumentsState.instruments.length() == 0,
                        rx.text("No rows yet. Run supabase/setup.sql in the SQL Editor."),
                    ),
                    spacing="1",
                    width="100%",
                ),
            ),
            rx.button(
                "Refresh",
                on_click=InstrumentsState.load_instruments,
                variant="soft",
            ),
            spacing="5",
            width="100%",
            align="start",
        ),
        title="Instruments",
    )


def index() -> rx.Component:
    """Root: send people to login or their role home."""
    return rx.fragment(
        rx.center(
            rx.text("Redirecting…", color=rx.color("gray", 11)),
            min_height="100vh",
        )
    )


app = rx.App()
app.add_page(
    index,
    route="/",
    title="Inventory · Sign in",
    on_load=AuthState.redirect_from_index,
)
app.add_page(
    login_page,
    route="/login",
    title="Sign in · Admin or User",
    on_load=AuthState.redirect_if_logged_in,
)
app.add_page(
    admin_page,
    route="/admin",
    title="Admin dashboard",
    on_load=AuthState.require_admin,
)
app.add_page(
    user_page,
    route="/user",
    title="User home",
    on_load=AuthState.require_user,
)
app.add_page(
    instruments_page,
    route="/instruments",
    title="Instruments",
    on_load=[AuthState.require_login, InstrumentsState.load_instruments],
)
