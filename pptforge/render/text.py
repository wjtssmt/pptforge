"""原生文本框：中文 eastAsia 字体显式设置，保证在 PowerPoint 中改字不回退。"""

from __future__ import annotations

from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Emu, Pt

from .theme import Theme

_ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}


def set_east_asian(run, font_cn: str) -> None:
    r_pr = run._r.get_or_add_rPr()
    ea = r_pr.find(qn("a:ea"))
    if ea is None:
        ea = parse_xml(f'<a:ea {nsdecls("a")} typeface=""/>')
        r_pr.append(ea)
    ea.set("typeface", font_cn)


def style_run(run, size: float, theme: Theme, color: str | RGBColor = "text", bold: bool = False) -> None:
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = theme.font_en
    run.font.color.rgb = color if isinstance(color, RGBColor) else theme.color(color)
    set_east_asian(run, theme.font_cn)


def add_text(
    slide,
    x: int,
    y: int,
    w: int,
    h: int,
    text: str,
    size: float = 14,
    *,
    theme: Theme,
    color: str | RGBColor = "text",
    bold: bool = False,
    align: str = "left",
    valign: str = "top",
    line_spacing: float = 1.25,
) :
    box = slide.shapes.add_textbox(Emu(int(x)), Emu(int(y)), Emu(int(w)), Emu(int(h)))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}[valign]
    p = tf.paragraphs[0]
    p.alignment = _ALIGN[align]
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = str(text)
    style_run(run, size, theme, color, bold)
    return box


def add_bullets(
    slide,
    x: int,
    y: int,
    w: int,
    h: int,
    items: list[str],
    *,
    theme: Theme,
    size: float = 14,
    marker: str = "•",
    color: str = "text",
    line_spacing: float = 1.3,
):
    box = slide.shapes.add_textbox(Emu(int(x)), Emu(int(y)), Emu(int(w)), Emu(int(h)))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = line_spacing
        p.space_after = Pt(6)
        run = p.add_run()
        run.text = f"{marker} {item}"
        style_run(run, size, theme, color)
    return box
