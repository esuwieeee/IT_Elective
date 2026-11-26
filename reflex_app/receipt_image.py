"""Render a store-style sales receipt as a JPEG image for download."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from reflex_app.currency import format_php

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
MONO = FONT_DIR / "DejaVuSansMono.ttf"
MONO_BOLD = FONT_DIR / "DejaVuSansMono-Bold.ttf"

PAPER = (255, 254, 249)
INK = (26, 28, 30)
MUTED = (58, 60, 62)
RULE = (90, 92, 94)
EDGE = (40, 42, 44)


def _font(path: Path, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(str(path), size=size)
    except OSError:
        return ImageFont.load_default()


def _center(
    draw: ImageDraw.ImageDraw,
    y: int,
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int],
    width: int,
) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(((width - tw) // 2, y), text, font=font, fill=fill)
    return y + (bbox[3] - bbox[1]) + 6


def _wrap(
    text: str,
    font: ImageFont.ImageFont,
    max_width: int,
    draw: ImageDraw.ImageDraw,
) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _fit_right(
    draw: ImageDraw.ImageDraw,
    value: str,
    font: ImageFont.ImageFont,
    max_width: float,
) -> str:
    if draw.textlength(value, font=font) <= max_width:
        return value
    shown = value
    while len(shown) > 4 and draw.textlength(shown + "…", font=font) > max_width:
        shown = shown[:-1]
    return shown + "…"


def _draw_serrated_top(draw: ImageDraw.ImageDraw, width: int, tooth: int = 14) -> None:
    draw.rectangle([(0, 0), (width, 12)], fill=EDGE)
    for x in range(0, width, tooth):
        draw.polygon([(x, 12), (x + tooth // 2, 0), (x + tooth, 12)], fill=PAPER)


def _draw_serrated_bottom(
    draw: ImageDraw.ImageDraw,
    width: int,
    top: int,
    tooth: int = 14,
) -> None:
    draw.rectangle([(0, top), (width, top + 12)], fill=EDGE)
    for x in range(0, width, tooth):
        draw.polygon(
            [(x, top), (x + tooth // 2, top + 12), (x + tooth, top)],
            fill=PAPER,
        )


def render_receipt_jpg(receipt: dict[str, Any]) -> bytes:
    """Paint a thermal-style receipt and return JPEG bytes."""
    width = 520
    margin = 36
    content_w = width - margin * 2
    tooth = 14

    font_title = _font(MONO_BOLD, 22)
    font_sub = _font(MONO, 13)
    font_body = _font(MONO, 14)
    font_bold = _font(MONO_BOLD, 15)
    font_total = _font(MONO_BOLD, 20)
    font_small = _font(MONO, 12)
    font_tiny = _font(MONO, 11)

    scratch = Image.new("RGB", (width, 10), PAPER)
    measure = ImageDraw.Draw(scratch)
    lines = list(receipt.get("receipt_lines") or [])

    estimated = 320
    for line in lines:
        name = str(line.get("name") or "Item")
        estimated += 18 * max(1, len(_wrap(name, font_body, content_w, measure)))
        estimated += 28
    estimated += 180
    height = max(680, estimated)

    img = Image.new("RGB", (width, height), PAPER)
    draw = ImageDraw.Draw(img)

    for grain_y in range(0, height, 4):
        draw.line([(0, grain_y), (width, grain_y)], fill=(245, 240, 228), width=1)

    _draw_serrated_top(draw, width, tooth)

    y = 28
    y = _center(draw, y, "*** OPUS & PEARL ***", font_title, INK, width)
    y = _center(draw, y, "MUSICAL INSTRUMENT STORE", font_sub, MUTED, width)
    y = _center(draw, y, "Manila · PHP", font_small, MUTED, width)
    y += 4

    dash = "- " * 22
    y = _center(draw, y, dash.strip(), font_tiny, RULE, width)
    y = _center(draw, y, "SALES RECEIPT", font_bold, INK, width)
    y = _center(draw, y, dash.strip(), font_tiny, RULE, width)

    meta = [
        ("DATE", str(receipt.get("created_label") or "—")),
        ("ORDER", str(receipt.get("short_id") or "—")),
        ("CASHIER", "STORE DESK"),
        ("CUSTOMER", str(receipt.get("user_email") or "—")),
    ]
    for label, value in meta:
        draw.text((margin, y), label, font=font_small, fill=MUTED)
        shown = _fit_right(draw, value, font_small, content_w - 90)
        vw = draw.textlength(shown, font=font_small)
        draw.text((width - margin - vw, y), shown, font=font_small, fill=INK)
        y += 20

    y = _center(draw, y + 2, dash.strip(), font_tiny, RULE, width)

    for line in lines:
        name = str(line.get("name") or "Item")
        qty = int(line.get("quantity") or 0)
        price_label = str(line.get("price_label") or format_php(line.get("price") or 0))
        total_label = str(
            line.get("line_total_label") or format_php(line.get("line_total") or 0)
        )
        for part in _wrap(name, font_body, content_w, draw):
            draw.text((margin, y), part, font=font_body, fill=INK)
            y += 18
        left = f"{qty} x {price_label}"
        draw.text((margin, y), left, font=font_small, fill=MUTED)
        tw = draw.textlength(total_label, font=font_bold)
        draw.text((width - margin - tw, y), total_label, font=font_bold, fill=INK)
        y += 26

    y = _center(draw, y, dash.strip(), font_tiny, RULE, width)

    qty_label = str(receipt.get("item_count") or 0)
    draw.text((margin, y), "QTY", font=font_bold, fill=INK)
    qw = draw.textlength(qty_label, font=font_bold)
    draw.text((width - margin - qw, y), qty_label, font=font_bold, fill=INK)
    y += 24

    total_label = str(receipt.get("total_label") or format_php(receipt.get("total") or 0))
    draw.text((margin, y), "TOTAL", font=font_total, fill=INK)
    tw = draw.textlength(total_label, font=font_total)
    draw.text((width - margin - tw, y), total_label, font=font_total, fill=INK)
    y += 30

    y = _center(draw, y, dash.strip(), font_tiny, RULE, width)
    y = _center(draw, y, "PAID — THANK YOU", font_bold, INK, width)
    y = _center(draw, y, "Please keep this receipt", font_small, MUTED, width)
    y = _center(draw, y, "for your records.", font_small, MUTED, width)
    y += 8

    bar_y = y
    bar_h = 42
    x = margin + 12
    pattern = (2, 1, 3, 1, 2, 4, 1, 2, 1, 3, 2, 1, 4, 2, 1, 2, 3, 1, 2, 1, 4, 1, 2, 3)
    for i, w in enumerate(pattern * 2):
        h = bar_h if i % 5 else int(bar_h * 0.85)
        draw.rectangle([(x, bar_y + (bar_h - h)), (x + w, bar_y + bar_h)], fill=INK)
        x += w + 2
        if x > width - margin - 12:
            break
    y = bar_y + bar_h + 10

    order_id = str(receipt.get("id") or "")
    y = _center(draw, y, f"*{order_id}*", font_tiny, MUTED, width)
    y += 8

    final_h = y + 20
    out = Image.new("RGB", (width, final_h), PAPER)
    out.paste(img.crop((0, 0, width, final_h - 12)), (0, 0))
    d2 = ImageDraw.Draw(out)
    _draw_serrated_bottom(d2, width, final_h - 12, tooth)

    buf = io.BytesIO()
    out.save(buf, format="JPEG", quality=92, optimize=True)
    return buf.getvalue()
