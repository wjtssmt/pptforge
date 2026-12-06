"""原生形状工具：所有图形均为 PowerPoint 可编辑对象。"""

from __future__ import annotations

from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.util import Emu, Pt

from .text import add_text
from .theme import Theme


def add_shape(
    slide,
    shape_type: MSO_SHAPE,
    x: int,
    y: int,
    w: int,
    h: int,
    *,
    theme: Theme,
    fill: str | RGBColor = "surface",
    line: str | RGBColor | None = None,
    line_width: float = 0.75,
):
    shp = slide.shapes.add_shape(shape_type, Emu(int(x)), Emu(int(y)), Emu(int(w)), Emu(int(h)))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill if isinstance(fill, RGBColor) else theme.color(fill)
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line if isinstance(line, RGBColor) else theme.color(line)
        shp.line.width = Pt(line_width)
    shp.shadow.inherit = False
    return shp


def add_rule(slide, x: int, y: int, w: int, *, theme: Theme, color: str = "accent", height: int = 42000) -> None:
    add_shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, height, theme=theme, fill=color)


def add_pill(slide, x: int, y: int, w: int, h: int, text: str, *, theme: Theme, color: str = "accent") -> None:
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, theme=theme, fill=color)
    add_text(slide, x, y, w, h, text, 12, theme=theme, color="surface", bold=True, align="center", valign="middle")


def add_card(
    slide,
    x: int,
    y: int,
    w: int,
    h: int,
    *,
    theme: Theme,
    no: str = "",
    head: str = "",
    body: str = "",
    accent: str = "primary",
):
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, theme=theme, fill="surface", line="bg", line_width=1)
    add_rule(slide, x, y, w, theme=theme, color=accent)
    pad = int(0.2 * 914400)
    cursor = y + pad
    if no:
        add_text(slide, x + pad, cursor, w - 2 * pad, 240000, no, 12, theme=theme, color=accent, bold=True)
        cursor += 260000
    if head:
        add_text(slide, x + pad, cursor, w - 2 * pad, 380000, head, 16, theme=theme, color="text", bold=True)
        cursor += 400000
    if body:
        add_text(slide, x + pad, cursor, w - 2 * pad, max(200000, y + h - cursor - pad), body, 14, theme=theme, color="muted", line_spacing=1.25)


def add_connector(slide, x1: int, y1: int, x2: int, y2: int, *, theme: Theme, color: str = "accent") -> None:
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Emu(int(x1)), Emu(int(y1)), Emu(int(x2)), Emu(int(y2)))
    line.line.color.rgb = theme.color(color)
    line.line.width = Pt(1.5)
    line.shadow.inherit = False
