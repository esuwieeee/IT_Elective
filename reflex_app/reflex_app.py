"""Reflex + Supabase instruments demo (local hosting)."""

from __future__ import annotations

import os

import reflex as rx
from dotenv import load_dotenv
from postgrest import APIError
from supabase import AsyncClient, acreate_client

load_dotenv()

_supabase: AsyncClient | None = None

# Shown when SUPABASE_URL / SUPABASE_PUBLISHABLE_KEY are missing so local
# hosting still works before you wire credentials.
_DEMO_INSTRUMENTS = [
    {"id": 1, "name": "violin"},
    {"id": 2, "name": "viola"},
    {"id": 3, "name": "cello"},
]


def _credentials_configured() -> bool:
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    return bool(url and key and not url.startswith("<") and not key.startswith("<"))


async def get_supabase() -> AsyncClient:
    """Create one async Supabase client and reuse it across event handlers."""
    global _supabase
    if _supabase is None:
        _supabase = await acreate_client(
            os.environ["SUPABASE_URL"],
            os.environ["SUPABASE_PUBLISHABLE_KEY"],
        )
    return _supabase


class State(rx.State):
    """Loads instruments from Supabase (or demo data when env is unset)."""

    instruments: list[dict] = []
    error: str = ""
    status: str = "Loading…"
    using_demo_data: bool = False

    async def load_instruments(self):
        self.error = ""
        self.using_demo_data = False

        if not _credentials_configured():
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
        except Exception as error:  # noqa: BLE001 — surface any client/network failure
            self.error = f"Could not reach Supabase: {error}"
            self.status = "Failed to load from Supabase"
            self.instruments = []
            return

        self.instruments = response.data or []
        count = len(self.instruments)
        self.status = f"Loaded {count} instrument{'s' if count != 1 else ''} from Supabase"


def index() -> rx.Component:
    return rx.container(
        rx.color_mode.button(position="top-right"),
        rx.vstack(
            rx.heading("Instruments", size="8"),
            rx.text(
                "Pure Python Reflex UI reading from a Supabase Postgres table.",
                size="4",
                color=rx.color("gray", 11),
            ),
            rx.cond(
                State.using_demo_data,
                rx.callout(
                    State.status,
                    icon="info",
                    color_scheme="amber",
                    width="100%",
                ),
                rx.text(State.status, size="2", color=rx.color("gray", 10)),
            ),
            rx.cond(
                State.error,
                rx.callout(State.error, icon="triangle_alert", color_scheme="red", width="100%"),
                rx.vstack(
                    rx.foreach(
                        State.instruments,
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
                        State.instruments.length() == 0,
                        rx.text("No rows yet. Run supabase/setup.sql in the SQL Editor."),
                    ),
                    spacing="1",
                    width="100%",
                ),
            ),
            rx.button(
                "Refresh",
                on_click=State.load_instruments,
                variant="soft",
            ),
            spacing="5",
            width="100%",
            max_width="32rem",
            padding_y="4rem",
        ),
        center_content=True,
    )


app = rx.App()
app.add_page(index, title="Instruments · Reflex + Supabase", on_load=State.load_instruments)
