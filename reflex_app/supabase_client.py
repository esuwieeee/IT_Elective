"""Shared async Supabase client."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from supabase import AsyncClient, acreate_client

load_dotenv()

_supabase: AsyncClient | None = None


def credentials_configured() -> bool:
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    return bool(url and key and not url.startswith("<") and not key.startswith("<"))


async def get_supabase() -> AsyncClient:
    global _supabase
    if _supabase is None:
        _supabase = await acreate_client(
            os.environ["SUPABASE_URL"],
            os.environ["SUPABASE_PUBLISHABLE_KEY"],
        )
    return _supabase
