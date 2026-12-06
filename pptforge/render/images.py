"""图片与原生图示：位图只承载画面，文字一律单独放可编辑文本框。"""

from __future__ import annotations

import io

from PIL import Image
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Emu

from ..schema import VisualSpec
from .shapes import add_connector, add_shape
from .text import add_text
from .theme import Theme

_DEFAULT_ITEMS = ["背景", "现状", "关键动作", "预期结果"]


def add_source_image(
    slide,
    blob: bytes,
    x: int,
    y: int,
    w: int,
    h: int,
    *,
    theme: Theme,
    caption: str = "",
) -> bool:
    if not blob:
        return False
    try:
        with Image.open(io.BytesIO(blob)) as im:
            iw, ih = im.size
        if iw <= 0 or ih <= 0:
            return False
        scale = min(w / iw, h / ih)
        dw, dh = int(iw * scale), int(ih * scale)
        px, py = int(x + (w - dw) / 2), int(y + (h - dh) / 2)
        slide.shapes.add_picture(io.BytesIO(blob), Emu(px), Emu(py), Emu(dw), Emu(dh))
    except Exception:
        return False
    if caption:
        add_text(slide, x, y + h - 220000, w, 200000, caption, 10, theme=theme, color="muted", align="center")
    return True


def add_native_diagram(
    slide,
    visual: VisualSpec,
    x: int,
    y: int,
    w: int,
    h: int,
    *,
    theme: Theme,
) -> None:
    kind = (visual.type or "").lower()
    items = [str(i) for i in visual.items if str(i).strip()][:6] or list(_DEFAULT_ITEMS)
    if kind == "image" or not kind or kind == "none":
        return
    if kind == "flow":
        _flow(slide, items, x, y, w, h, theme=theme)
    elif kind == "cycle":
        _cycle(slide, items[:4], x, y, w, h, theme=theme)
    elif kind == "matrix":
        _matrix(slide, items[:4], x, y, w, h, theme=theme)
    elif kind == "pyramid":
        _pyramid(slide, items[:3], x, y, w, h, theme=theme)
    elif kind == "funnel":
        _funnel(slide, items[:3], x, y, w, h, theme=theme)
    elif kind == "timeline":
        _timeline(slide, items[:5], x, y, w, h, theme=theme)
    elif kind == "arrow":
        _arrow(slide, items[:3], x, y, w, h, theme=theme)


def _label(slide, text: str, x: int, y: int, w: int, h: int, *, theme: Theme, color: str = "text") -> None:
    add_text(slide, x, y, w, h, text, 14, theme=theme, color=color, bold=True, align="center", valign="middle")


def _flow(slide, items, x, y, w, h, *, theme):
    n = max(2, len(items))
    gap = int(w * 0.035)
    bw = int((w - gap * (n - 1)) / n)
    for i, item in enumerate(items[:n]):
        bx = x + i * (bw + gap)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, bx, y + h // 4, bw, h // 2, theme=theme, fill="surface", line="primary")
        _label(slide, item, bx + int(bw * 0.06), y + h // 4, int(bw * 0.88), h // 2, theme=theme)
        if i < n - 1:
            add_shape(slide, MSO_SHAPE.RIGHT_ARROW, bx + bw + int(gap * 0.1), y + int(h * 0.43), int(gap * 0.8), int(h * 0.14), theme=theme, fill="accent")


def _cycle(slide, items, x, y, w, h, *, theme):
    positions = [(0, 0), (2, 0), (2, 2), (0, 2)]
    bw, bh = int(w * 0.36), int(h * 0.32)
    for i, item in enumerate(items):
        gx, gy = positions[i % 4]
        bx = x + int(gx * w * 0.32)
        by = y + int(gy * h * 0.32)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, bx, by, bw, bh, theme=theme, fill="surface", line="primary")
        _label(slide, item, bx + int(bw * 0.06), by, int(bw * 0.88), bh, theme=theme)
        nx, ny = positions[(i + 1) % 4]
        add_connector(slide, bx + bw, by + bh // 2, x + int(nx * w * 0.32), y + int(ny * h * 0.32) + bh // 2, theme=theme)


def _matrix(slide, items, x, y, w, h, *, theme):
    gap = int(min(w, h) * 0.04)
    bw, bh = (w - gap) // 2, (h - gap) // 2
    for i, item in enumerate(items):
        bx = x + (i % 2) * (bw + gap)
        by = y + (i // 2) * (bh + gap)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, bx, by, bw, bh, theme=theme, fill="surface" if i % 2 == 0 else "bg", line="primary")
        _label(slide, item, bx + int(bw * 0.08), by + int(bh * 0.3), int(bw * 0.84), int(bh * 0.4), theme=theme)


def _pyramid(slide, items, x, y, w, h, *, theme):
    n = max(2, len(items))
    level_h = h // n
    for i, item in enumerate(items):
        ratio = 0.35 + 0.65 * i / max(1, n - 1)
        bw = int(w * ratio)
        bx = x + (w - bw) // 2
        by = y + i * level_h
        add_shape(slide, MSO_SHAPE.TRAPEZOID, bx, by, bw, level_h - 20000, theme=theme, fill="primary" if i % 2 == 0 else "accent")
        _label(slide, item, bx, by, bw, level_h - 20000, theme=theme, color="surface")


def _funnel(slide, items, x, y, w, h, *, theme):
    n = max(2, len(items))
    level_h = h // n
    for i, item in enumerate(items):
        ratio = 1.0 - 0.6 * i / max(1, n - 1)
        bw = int(w * ratio)
        bx = x + (w - bw) // 2
        by = y + i * level_h
        shp = add_shape(slide, MSO_SHAPE.TRAPEZOID, bx, by, bw, level_h - 20000, theme=theme, fill="accent" if i % 2 == 0 else "primary")
        shp.rotation = 180
        _label(slide, item, bx, by, bw, level_h - 20000, theme=theme, color="surface")


def _timeline(slide, items, x, y, w, h, *, theme):
    line_y = y + h // 2
    add_connector(slide, x + int(w * 0.05), line_y, x + int(w * 0.95), line_y, theme=theme, color="primary")
    n = max(2, len(items))
    for i, item in enumerate(items):
        cx = x + int(w * (0.08 + 0.84 * i / (n - 1)))
        add_shape(slide, MSO_SHAPE.OVAL, cx - int(h * 0.07), line_y - int(h * 0.07), int(h * 0.14), int(h * 0.14), theme=theme, fill="accent")
        top = line_y + int(h * 0.14) if i % 2 == 0 else y
        add_text(slide, cx - int(w * 0.11), top, int(w * 0.22), int(h * 0.3), item, 14, theme=theme, color="text", align="center", valign="middle")


def _arrow(slide, items, x, y, w, h, *, theme):
    add_shape(slide, MSO_SHAPE.CHEVRON, x, y + int(h * 0.25), w, int(h * 0.5), theme=theme, fill="primary")
    n = max(1, len(items))
    for i, item in enumerate(items):
        bx = x + int(w * 0.06 + i * w * 0.3)
        _label(slide, item, bx, y + int(h * 0.3), int(w * 0.26), int(h * 0.4), theme=theme, color="surface")
