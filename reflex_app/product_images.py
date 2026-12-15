"""Upload product photos to Supabase Storage (bucket: product-images)."""

from __future__ import annotations

import inspect
import mimetypes
import os
import uuid
from pathlib import Path

from reflex_app.supabase_client import credentials_configured, get_supabase

BUCKET = "product-images"
_MAX_BYTES = 5 * 1024 * 1024  # keep in sync with supabase/storage.sql


def _content_type(filename: str) -> str:
    guessed, _ = mimetypes.guess_type(filename)
    if guessed and guessed.startswith("image/"):
        return guessed
    return "image/jpeg"


def _fallback_public_url(path: str) -> str:
    base = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    return f"{base}/storage/v1/object/public/{BUCKET}/{path.lstrip('/')}"


async def _public_url(supabase, path: str) -> str:
    raw = supabase.storage.from_(BUCKET).get_public_url(path)
    if inspect.isawaitable(raw):
        raw = await raw
    url = str(raw or "").strip().rstrip("?")
    return url or _fallback_public_url(path)


async def upload_product_image(*, filename: str, data: bytes) -> str:
    """Upload bytes to the public product-images bucket. Returns the public URL."""
    if not credentials_configured():
        raise RuntimeError(
            "Supabase is not configured. Set SUPABASE_URL and "
            "SUPABASE_PUBLISHABLE_KEY in .env."
        )
    if not data:
        raise ValueError("Image file is empty.")
    if len(data) > _MAX_BYTES:
        raise ValueError("Image is larger than 5 MB.")

    safe = Path(filename or "product.jpg").name
    ext = Path(safe).suffix.lower() or ".jpg"
    if ext not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        ext = ".jpg"
    path = f"products/{uuid.uuid4().hex}{ext}"
    content_type = _content_type(safe if Path(safe).suffix else f"product{ext}")

    supabase = await get_supabase()
    await supabase.storage.from_(BUCKET).upload(
        path,
        data,
        file_options={
            "content-type": content_type,
            "upsert": "true",
        },
    )
    public = await _public_url(supabase, path)
    if not public.startswith("http"):
        raise RuntimeError(f"Upload succeeded but public URL looks invalid: {public!r}")
    return public
