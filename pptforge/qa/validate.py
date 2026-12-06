"""成品扫描：可编辑性、字号、溢出风险、占位残留与结构统计。"""

from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn

from ..schema import QAIssue, QAReport


def _walk(shapes, depth: int = 0):
    for shape in shapes:
        yield shape, depth
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _walk(shape.shapes, depth + 1)

_PLACEHOLDER_WORDS = ("单击此处", "点击输入", "输入标题", "输入正文", "lorem ipsum", "todo", "待补充")


def _is_caption(text: str) -> bool:
    return (
        text.startswith(("来源：", "图：", "— ", "– "))
        or bool(re.fullmatch(r"\d{2}\s*/\s*\d{2}", text.strip()))
    )


def scan(path: str | Path, min_body_pt: float = 14.0, min_caption_pt: float = 10.0) -> QAReport:
    p = Path(path)
    prs = Presentation(str(p))
    report = QAReport(slides=len(prs.slides))
    full_area = prs.slide_width * prs.slide_height
    stats = {"text_shapes": 0, "pictures": 0, "charts": 0, "tables": 0, "min_font_pt": None}
    min_font = 999.0

    for idx, slide in enumerate(prs.slides, 1):
        texts = 0
        pics = 0
        pic_area = 0
        for shape, depth in _walk(slide.shapes):
            if shape.has_chart:
                stats["charts"] += 1
            if shape.has_table:
                stats["tables"] += 1
            if shape.shape_type == 13:
                pics += 1
                stats["pictures"] += 1
                try:
                    pic_area += shape.width * shape.height
                except TypeError:
                    pass
            if not shape.has_text_frame or not shape.text_frame.text.strip():
                continue
            texts += 1
            stats["text_shapes"] += 1
            content = shape.text_frame.text.strip()
            for word in _PLACEHOLDER_WORDS:
                if word in content.lower():
                    report.issues.append(QAIssue(level="error", code="PLACEHOLDER_RESIDUE",
                                                 message=f"第 {idx} 页存在占位文字：{word}", slide=idx))
            if depth == 0 and (shape.left < 0 or shape.top < 0 or shape.left + shape.width > prs.slide_width + 120000 or shape.top + shape.height > prs.slide_height + 120000):
                report.issues.append(QAIssue(level="error", code="OUT_OF_BOUNDS",
                                             message=f"第 {idx} 页文本超出画布：{content[:20]}", slide=idx))
            for para in shape.text_frame.paragraphs:
                for run in para.runs:
                    if run.font.size:
                        size = run.font.size.pt
                        min_font = min(min_font, size)
                        if size < min_caption_pt:
                            report.issues.append(QAIssue(level="error", code="FONT_TOO_SMALL",
                                                         message=f"第 {idx} 页字号 {size}pt 低于注释下限", slide=idx))
                        elif size < min_body_pt and len(content) > 30 and not _is_caption(content):
                            report.issues.append(QAIssue(level="warning", code="BODY_FONT_SMALL",
                                                         message=f"第 {idx} 页正文 {size}pt 低于 {min_body_pt}pt", slide=idx))
                    if any(0x4E00 <= ord(ch) <= 0x9FFF for ch in run.text):
                        r_pr = run._r.get_or_add_rPr()
                        ea = r_pr.find(qn("a:ea"))
                        if ea is None or not ea.get("typeface"):
                            report.issues.append(QAIssue(level="warning", code="EA_FONT_MISSING",
                                                         message=f"第 {idx} 页中文字段未声明 eastAsia 字体", slide=idx))
        if pics == 1 and texts == 0:
            report.issues.append(QAIssue(level="error", code="IMAGE_ONLY_SLIDE",
                                         message=f"第 {idx} 页疑似整页图片且无文本", slide=idx))
        if pic_area > 0.92 * full_area and texts < 2:
            report.issues.append(QAIssue(level="error", code="IMAGE_DOMINATES",
                                         message=f"第 {idx} 页图片覆盖过大且文字极少", slide=idx))
        if texts > 22:
            report.issues.append(QAIssue(level="warning", code="TOO_MANY_TEXTBOXES",
                                         message=f"第 {idx} 页文本框 {texts} 个，维护成本高", slide=idx))

    stats["min_font_pt"] = round(min_font, 1) if min_font < 999 else None
    report.stats = stats
    report.passed = not any(i.level == "error" for i in report.issues)
    return report
