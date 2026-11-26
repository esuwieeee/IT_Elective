"""Opus & Pearl atelier design tokens (from reference UI, PHP store)."""

from __future__ import annotations

# Core palette
SURFACE = "#f9f9fc"
ON_SURFACE = "#1a1c1e"
ON_SURFACE_VARIANT = "#4d4635"
PRIMARY = "#735c00"
PRIMARY_CONTAINER = "#d4af37"
PRIMARY_FIXED = "#ffe088"
ON_PRIMARY = "#ffffff"
ON_PRIMARY_FIXED = "#241a00"
SECONDARY = "#635d58"
TERTIARY = "#705b3f"
TERTIARY_FIXED = "#fbdebb"
OUTLINE = "#7f7663"
OUTLINE_VARIANT = "#d0c5af"
SURFACE_LOW = "#f3f3f6"
SURFACE_CONTAINER = "#eeeef0"
SURFACE_HIGH = "#e8e8ea"
SURFACE_HIGHEST = "#e2e2e5"
SURFACE_LOWEST = "#ffffff"
INVERSE_SURFACE = "#2f3133"
ERROR = "#ba1a1a"

# Admin desk — higher contrast on light surfaces (readable, not washed out)
ADMIN_INK = "#15181c"
ADMIN_MUTED = "#3d4450"
ADMIN_BORDER = "#8b939e"
ADMIN_PANEL = "#eef1f4"
ADMIN_ROW = "#ffffff"
ADMIN_ACCENT = "#5c4a00"

FONT_DISPLAY = '"Playfair Display", Georgia, serif'
FONT_BODY = '"Manrope", system-ui, sans-serif'
FONT_RECEIPT = '"IBM Plex Mono", "Courier New", ui-monospace, monospace'

SHADOW_SOFT = "0 8px 32px rgba(212,175,55,0.05), 0 2px 8px rgba(30,32,34,0.02)"
SHADOW_HOVER = "0 24px 54px rgba(212,175,55,0.12), 0 8px 20px rgba(30,32,34,0.04)"
SHADOW_HEADER = "0 8px 32px rgba(212,175,55,0.04), 0 2px 8px rgba(30,32,34,0.02)"

GLOBAL_STYLE = {
    "font_family": FONT_BODY,
    "background": SURFACE,
    "color": ON_SURFACE,
    "::selection": {
        "background": PRIMARY_FIXED,
        "color": ON_PRIMARY_FIXED,
    },
}

STYLESHEETS = [
    "https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600;700&family=Manrope:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,400;0,500;0,600;1,400&display=swap",
    "/atelier.css",
]
