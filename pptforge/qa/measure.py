"""中文宽度预算：先算后写，避免渲染完才发现溢出。"""

from __future__ import annotations

from ..schema import QAIssue, SlidePlan

EMU_PER_PT = 12700
EMU_PER_INCH = 914400


def est_width(text: str, size_pt: float) -> float:
    pts = 0.0
    for ch in text or "":
        o = ord(ch)
        if 0x4E00 <= o <= 0x9FFF or 0x3000 <= o <= 0x303F:
            pts += 1.0
        elif ch.isdigit():
            pts += 0.58
        elif ch == " ":
            pts += 0.34
        elif ch.isalpha():
            pts += 0.56
        else:
            pts += 0.60
    return pts * size_pt * EMU_PER_PT


def lines_needed(text: str, size_pt: float, box_w_emu: float) -> int:
    if box_w_emu <= 0:
        return 999
    width = est_width(text, size_pt)
    return max(1, int(width / box_w_emu) + (1 if width % box_w_emu else 0))


def budget_check(label: str, text: str, size_pt: float, box_w_emu: int, box_h_emu: int, problems: list[str]) -> None:
    need = lines_needed(text, size_pt, box_w_emu)
    line_h = size_pt * 1.35 * EMU_PER_PT
    avail = max(1, int(box_h_emu / line_h)) if line_h else 1
    if need > avail:
        problems.append(f"{label} 溢出：需 {need} 行，仅容 {avail} 行")


def check_plan(plan: SlidePlan, text_box_width: int = 7500000, body_box_height: int = 1200000) -> list[QAIssue]:
    """基于数据契约做渲染前预算检查，返回问题列表。"""
    issues: list[QAIssue] = []
    if len(plan.slides) < 6:
        issues.append(QAIssue(level="warning", code="PAGES_FEW", message="页数少于 6 页，叙事可能偏薄"))

    consecutive: dict[str, int] = {}
    layouts_used: set[str] = set()
    for slide in plan.slides:
        layouts_used.add(slide.layout)
        consecutive[slide.layout] = consecutive.get(slide.layout, 0) + 1
        if consecutive[slide.layout] > 2:
            issues.append(QAIssue(level="warning", code="LAYOUT_REPEAT",
                                  message=f"第 {slide.id} 页连续第 3 次使用 {slide.layout}", slide=slide.id))
        for other in set(consecutive) - {slide.layout}:
            consecutive[other] = 0

        if not slide.takeaway:
            issues.append(QAIssue(level="error", code="NO_TAKEAWAY", message=f"第 {slide.id} 页缺少 takeaway", slide=slide.id))
        if not slide.evidence:
            issues.append(QAIssue(level="warning", code="NO_EVIDENCE", message=f"第 {slide.id} 页缺少 evidence", slide=slide.id))
        limit = int(slide.budget.get("max_chars_per_body", 96))
        for idx, b in enumerate(slide.blocks):
            text = b.body or b.head or b.value or b.label
            if len(text) > limit:
                issues.append(QAIssue(level="error", code="BODY_TOO_LONG",
                                      message=f"第 {slide.id} 页卡片 {idx+1} 超出 {limit} 字", slide=slide.id))
            if b.head:
                problems: list[str] = []
                budget_check(f"第 {slide.id} 页卡片标题", b.head, 16, text_box_width, 400000, problems)
                for p in problems:
                    issues.append(QAIssue(level="warning", code="OVERFLOW_ESTIMATE", message=p, slide=slide.id))
    if len(plan.slides) >= 10 and len(layouts_used) < 7:
        issues.append(QAIssue(level="warning", code="LAYOUT_MONOTONY",
                              message=f"全篇仅使用 {len(layouts_used)} 种版式，建议不少于 7 种"))
    return issues
