"""版式注册表：14 种原生可编辑版式，全部由形状/文本/图表/表格构成。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Emu, Pt

from ..schema import BlockSpec, SlideSpec, SourceDocument, VisualSpec
from .charts import add_native_chart
from .grid import (
    BODY_TOP,
    COL_W,
    CONTENT_W,
    FOOTER_Y,
    GUTTER,
    MARGIN_X,
    MARGIN_Y,
    ROW_UNIT,
    SLIDE_H,
    SLIDE_W,
    col_x,
    span,
)
from .images import add_native_diagram, add_source_image
from .shapes import add_card, add_connector, add_pill, add_rule, add_shape
from .text import add_bullets, add_text, style_run
from .theme import Theme


@dataclass
class RenderContext:
    theme: Theme
    source: SourceDocument | None
    page_no: int
    total: int


def _base(slide, spec: SlideSpec, ctx: RenderContext) -> int:
    theme = ctx.theme
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = theme.bg
    add_rule(slide, MARGIN_X, MARGIN_Y, span(2), theme=theme, color="accent")
    if spec.title:
        add_text(slide, MARGIN_X, MARGIN_Y + int(0.12 * 914400), CONTENT_W, 560000, spec.title, 30,
                 theme=theme, color="primary", bold=True)
    if spec.subtitle:
        add_text(slide, MARGIN_X, MARGIN_Y + int(0.58 * 914400), CONTENT_W, 300000, spec.subtitle, 14,
                 theme=theme, color="muted")
    if spec.takeaway:
        add_text(slide, MARGIN_X, FOOTER_Y - 380000, CONTENT_W, 300000, "结论：" + spec.takeaway, 14,
                 theme=theme, color="accent", bold=True)
    evidence = spec.evidence or (ctx.source.source_path if ctx.source else "")
    add_text(slide, MARGIN_X, FOOTER_Y, span(9), 200000, f"来源：{evidence}", 10, theme=theme, color="muted")
    add_text(slide, col_x(10), FOOTER_Y, span(2), 200000, f"{ctx.page_no:02d} / {ctx.total:02d}", 10,
             theme=theme, color="muted", align="right")
    return BODY_TOP + 120000


def render_cover(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    t = ctx.theme
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = t.primary
    add_shape(slide, MSO_SHAPE.RECTANGLE, 0, 0, int(SLIDE_W * 0.06), SLIDE_H, theme=t, fill="accent")
    add_shape(slide, MSO_SHAPE.OVAL, int(SLIDE_W * 0.72), -800000, int(SLIDE_W * 0.48), int(SLIDE_W * 0.48),
              theme=t, fill="primary", line="accent", line_width=1)
    add_text(slide, MARGIN_X, int(SLIDE_H * 0.27), span(10), 900000, spec.title, 42,
             theme=t, color="surface", bold=True)
    add_rule(slide, MARGIN_X, int(SLIDE_H * 0.47), span(3), theme=t, color="accent")
    if spec.subtitle:
        add_text(slide, MARGIN_X, int(SLIDE_H * 0.51), span(9), 600000, spec.subtitle, 18,
                 theme=t, color="surface")
    add_text(slide, MARGIN_X, int(SLIDE_H * 0.84), span(8), 340000,
             "由 Word / PDF 文档与指定模板生成 · 全部内容可编辑", 14, theme=t, color="surface")


def render_agenda(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    items = spec.blocks or [BlockSpec(head=spec.title)]
    columns = 2 if len(items) > 4 else 1
    per_col = (len(items) + columns - 1) // columns
    for i, b in enumerate(items):
        col, row = divmod(i, per_col)
        x = MARGIN_X + col * (span(6) + GUTTER)
        yy = y + row * int(ROW_UNIT * 5.2)
        add_pill(slide, x, yy, 620000, 360000, b.no or f"{i+1:02d}", theme=ctx.theme, color="accent")
        add_text(slide, x + 760000, yy + 30000, span(5) - 760000, 380000, b.head, 18,
                 theme=ctx.theme, color="text", bold=True)
        add_rule(slide, x + 760000, yy + 460000, span(4), theme=ctx.theme, color="bg")


def render_section(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    t = ctx.theme
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = t.primary
    add_text(slide, MARGIN_X, BODY_TOP, span(3), 1800000, (spec.subtitle or "01").split("/")[0].strip(), 64,
             theme=t, color="accent", bold=True)
    add_text(slide, MARGIN_X, BODY_TOP + 1900000, span(7), 900000, spec.title, 36,
             theme=t, color="surface", bold=True)
    if spec.takeaway:
        add_text(slide, MARGIN_X, BODY_TOP + 2900000, span(7), 600000, spec.takeaway, 16,
                 theme=t, color="surface")
    add_native_diagram(slide, spec.visual, col_x(8), BODY_TOP, span(4), 3000000, theme=t)


def render_statement(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    t = ctx.theme
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, MARGIN_X, y, span(12), 1200000, theme=t, fill="surface", line="bg")
    add_text(slide, MARGIN_X + 280000, y + 180000, span(11), 840000, spec.takeaway or spec.title, 24,
             theme=t, color="primary", bold=True, valign="middle")
    body = [b.body or b.head for b in spec.blocks if (b.body or b.head)][:3]
    if body:
        add_bullets(slide, MARGIN_X, y + 1400000, span(7), 2200000, body, theme=t, size=14)
    add_native_diagram(slide, spec.visual, col_x(8), y + 1400000, span(5), 2200000, theme=t)


def render_cards(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    items = spec.blocks[:4] or [BlockSpec(head=spec.takeaway)]
    n = len(items)
    cols_each = 12 // n
    card_w = span(cols_each) - GUTTER // 2
    card_h = min(3600000, FOOTER_Y - y - 520000)
    for i, b in enumerate(items):
        x = MARGIN_X + i * (card_w + GUTTER // 2)
        add_card(slide, x, y, card_w, card_h, theme=ctx.theme,
                 no=b.no or f"{i+1:02d}", head=b.head or b.body[:20], body=b.body if b.head else "",
                 accent="primary" if i % 2 == 0 else "accent")
    if spec.visual.type:
        add_native_diagram(slide, spec.visual, MARGIN_X, y + card_h + 200000, CONTENT_W, 420000, theme=ctx.theme)


def render_pain(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    items = spec.blocks[:2] or [BlockSpec(head="痛点一", body=spec.takeaway)]
    card_w = span(5)
    for i, b in enumerate(items):
        x = MARGIN_X if i == 0 else MARGIN_X + card_w + GUTTER
        add_card(slide, x, y, card_w, 2800000, theme=ctx.theme,
                 no=b.no or f"0{i+1}", head=b.head or "关键痛点", body=b.body, accent="accent")
    add_connector(slide, MARGIN_X + span(10) + GUTTER, y + 1400000, SLIDE_W - MARGIN_X - 300000, y + 1400000, theme=ctx.theme)
    add_shape(slide, MSO_SHAPE.UP_ARROW, col_x(10), y + 700000, span(2), 1400000, theme=ctx.theme, fill="primary")
    add_text(slide, col_x(10), y + 2200000, span(2), 700000, spec.visual.label or "由此带来的后果", 16,
             theme=ctx.theme, color="primary", bold=True, align="center")


def render_kpi(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    items = [b for b in spec.blocks if b.value or b.body][:4]
    if not items:
        items = [BlockSpec(value="—", label=spec.takeaway)]
    n = len(items)
    cols_each = 12 // n
    w = span(cols_each) - GUTTER // 2
    for i, b in enumerate(items):
        x = MARGIN_X + i * (w + GUTTER // 2)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, 2600000, theme=ctx.theme, fill="surface", line="bg")
        value = b.value or b.body[:8]
        add_text(slide, x, y + 420000, w, 1000000, value, 46, theme=ctx.theme, color="accent", bold=True, align="center")
        if b.unit or b.label:
            add_text(slide, x, y + 1500000, w, 400000, b.unit or b.label, 14, theme=ctx.theme, color="text", align="center")
        if b.unit and b.label:
            add_text(slide, x + 160000, y + 2000000, w - 320000, 420000, b.label, 14, theme=ctx.theme, color="muted", align="center")
        if b.evidence:
            add_text(slide, x, y + 2320000, w, 220000, b.evidence, 10, theme=ctx.theme, color="muted", align="center")


def _set_cell(cell, text: str, theme: Theme, size: float = 14, bold: bool = False, color: str = "text") -> None:
    tf = cell.text_frame
    tf.clear()
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = str(text)
    style_run(run, size, theme, color, bold)


def _draw_table(slide, spec: SlideSpec, ctx: RenderContext, y: int) -> None:
    if not spec.table or not spec.table.headers:
        return
    headers = spec.table.headers
    rows = spec.table.rows[:8]
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Emu(MARGIN_X), Emu(y),
                                   Emu(CONTENT_W), Emu(min(4000000, FOOTER_Y - y - 450000)))
    table = shape.table
    for c, head in enumerate(headers):
        _set_cell(table.cell(0, c), head, ctx.theme, 14, True, "surface")
        table.cell(0, c).fill.solid()
        table.cell(0, c).fill.fore_color.rgb = ctx.theme.primary
    for r, row in enumerate(rows, 1):
        for c in range(len(headers)):
            value = row[c] if c < len(row) else ""
            _set_cell(table.cell(r, c), value, ctx.theme, 14)
            table.cell(r, c).fill.solid()
            table.cell(r, c).fill.fore_color.rgb = ctx.theme.surface if r % 2 else ctx.theme.bg


def render_table(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    _draw_table(slide, spec, ctx, y)


def render_chart(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    if spec.chart:
        add_native_chart(slide, spec.chart, MARGIN_X, y, span(7), 3400000, theme=ctx.theme)
    if spec.table and not spec.chart:
        _draw_table(slide, spec, ctx, y)
    x2 = col_x(8)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x2, y, span(4), 3400000, theme=ctx.theme, fill="surface", line="bg")
    add_text(slide, x2 + 220000, y + 220000, span(4) - 440000, 300000, "关键结论", 14, theme=ctx.theme, color="accent", bold=True)
    add_text(slide, x2 + 220000, y + 700000, span(4) - 440000, 1100000, spec.takeaway, 18, theme=ctx.theme, color="primary", bold=True)
    add_text(slide, x2 + 220000, y + 1900000, span(4) - 440000, 300000, "这说明什么", 14, theme=ctx.theme, color="accent", bold=True)
    add_text(slide, x2 + 220000, y + 2300000, span(4) - 440000, 900000,
             "数据趋势与业务动作对应关系，见原文证据。", 14, theme=ctx.theme, color="muted")


def render_timeline(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    add_native_diagram(slide, spec.visual or VisualSpec(type="timeline"),
                       MARGIN_X, y + 200000, CONTENT_W, 2600000, theme=ctx.theme)
    body = [b.body or b.head for b in spec.blocks if (b.body or b.head)][:4]
    if body:
        add_bullets(slide, MARGIN_X, y + 3000000, CONTENT_W, 1100000, body, theme=ctx.theme, size=14)


def render_image_text(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    img_w = span(6)
    img_h = min(3600000, FOOTER_Y - y - 450000)
    placed = False
    if spec.visual.image_id and ctx.source:
        asset = next((i for i in ctx.source.images if i.id == spec.visual.image_id), None)
        if asset:
            placed = add_source_image(slide, asset.blob, MARGIN_X, y, img_w, img_h, theme=ctx.theme,
                                      caption=f"图：{spec.title}")
    if not placed:
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, MARGIN_X, y, img_w, img_h, theme=ctx.theme, fill="bg", line="primary")
        add_native_diagram(slide, spec.visual or VisualSpec(type="cycle"),
                           MARGIN_X + 200000, y + 300000, img_w - 400000, img_h - 600000, theme=ctx.theme)
    x2 = col_x(7)
    add_text(slide, x2, y, span(5), 500000, "要点解读", 18, theme=ctx.theme, color="primary", bold=True)
    body = [b.body or b.head for b in spec.blocks if (b.body or b.head)][:4] or [spec.takeaway]
    add_bullets(slide, x2, y + 600000, span(5), 2600000, body, theme=ctx.theme, size=14)


def render_comparison(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    labels = ["现状", "改进后"]
    for i in range(2):
        x = MARGIN_X + i * (span(6) + GUTTER)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, span(6), 3200000, theme=ctx.theme,
                  fill="surface", line="primary" if i == 0 else "accent")
        add_pill(slide, x + 180000, y + 180000, 900000, 340000, labels[i], theme=ctx.theme,
                 color="primary" if i == 0 else "accent")
        items = [b.body or b.head for b in spec.blocks if (b.body or b.head)]
        subset = items[:2] if i == 0 else items[2:4] or items[:2]
        add_bullets(slide, x + 180000, y + 750000, span(6) - 360000, 2200000, subset or [spec.takeaway],
                    theme=ctx.theme, size=14)


def render_quote(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    add_text(slide, MARGIN_X, y, span(2), 1200000, "“", 88, theme=ctx.theme, color="accent", bold=True)
    add_text(slide, MARGIN_X, y + 1000000, CONTENT_W, 2100000,
             spec.quote or spec.takeaway, 28, theme=ctx.theme, color="primary", bold=True)
    if spec.attribution:
        add_text(slide, MARGIN_X, y + 3300000, CONTENT_W, 400000, "— " + spec.attribution, 14,
                 theme=ctx.theme, color="muted", align="right")


def render_closing(slide, spec: SlideSpec, ctx: RenderContext) -> None:
    y = _base(slide, spec, ctx)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, MARGIN_X, y, span(12), 1200000, theme=ctx.theme, fill="primary")
    add_text(slide, MARGIN_X + 280000, y + 160000, span(11), 880000, spec.takeaway, 22,
             theme=ctx.theme, color="surface", bold=True, valign="middle")
    items = [b.body or b.head for b in spec.blocks if (b.body or b.head)][:4]
    add_bullets(slide, MARGIN_X, y + 1500000, CONTENT_W, 2200000, items or ["按原文证据补充后续动作"],
                theme=ctx.theme, size=14, marker="→")


LAYOUTS: dict[str, Callable[[object, SlideSpec, RenderContext], None]] = {
    "cover": render_cover,
    "agenda": render_agenda,
    "section": render_section,
    "statement": render_statement,
    "cards": render_cards,
    "pain": render_pain,
    "kpi": render_kpi,
    "chart": render_chart,
    "table": render_table,
    "timeline": render_timeline,
    "image_text": render_image_text,
    "comparison": render_comparison,
    "quote": render_quote,
    "closing": render_closing,
}
