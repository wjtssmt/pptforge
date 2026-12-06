"""确定性规划器：无 LLM 也能产出版式多样、证据可追溯的 SlidePlan。"""

from __future__ import annotations

import json
import re
from collections import OrderedDict
from pathlib import Path
from typing import Any

from ..schema import (
    BlockSpec,
    BlockType,
    ChartSpec,
    PlanMeta,
    SeriesSpec,
    SlidePlan,
    SlideSpec,
    SourceDocument,
    TableSpec,
    TemplateProfile,
    VisualSpec,
)

_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:%|％|亿元|万元|亿|万|倍|个|人|天|小时|年|月|项|条|次)")
_DIAGRAMS = ["flow", "cycle", "matrix", "pyramid", "funnel", "timeline", "arrow"]


def clean(text: str, limit: int = 96) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip("，。、；：,.;:") + "…"


def takeaway(text: str, limit: int = 46) -> str:
    sentence = re.split(r"[。！？!?；;]", text or "")[0]
    return clean(sentence or text, limit)


def _sections(source: SourceDocument) -> list[dict[str, Any]]:
    groups: OrderedDict[str, list[Any]] = OrderedDict()
    current = "概览"
    for block in source.blocks:
        if block.type in (BlockType.H1, BlockType.H2) and block.text:
            current = clean(block.text, 40)
            groups.setdefault(current, [])
        elif block.type != BlockType.H3:
            groups.setdefault(current, []).append(block)
    groups = OrderedDict((k, v) for k, v in groups.items() if v or k != "概览")
    if not groups:
        groups = {"概览": list(source.blocks)}
    sections = [{"title": k, "blocks": v} for k, v in groups.items()]
    if len(sections) > 14:
        kept = sections[:13]
        tail = [b for s in sections[13:] for b in s["blocks"]]
        if tail:
            kept.append({"title": "补充要点", "blocks": tail})
        sections = kept
    return sections


def _chunk(items: list[Any], size: int) -> list[list[Any]]:
    return [items[i : i + size] for i in range(0, len(items), size)]


def _avoid_repeat(layout: str, recent: list[str]) -> str:
    if len(recent) >= 2 and recent[-1] == recent[-2] == layout:
        for alt in ("statement", "comparison", "pain", "quote", "timeline", "kpi"):
            if alt not in recent[-2:]:
                return alt
    return layout


def _layout_for(items: list[Any], hint: int, charts_enabled: bool) -> tuple[str, VisualSpec, ChartSpec | None, TableSpec | None]:
    types = [b.type for b in items]
    texts = [b.text for b in items if b.text]
    visual = VisualSpec()
    chart = None
    table = None

    for b in items:
        if b.type == BlockType.TABLE and b.rows:
            rows = b.rows
            headers = rows[0] if rows else []
            body_rows = rows[1:] if len(rows) > 1 else rows
            table = TableSpec(headers=[clean(c, 24) for c in headers], rows=[[clean(c, 40) for c in r] for r in body_rows[:6]])
            if charts_enabled and len(body_rows) >= 2 and len(headers) >= 2:
                numeric_col = None
                for col in range(1, len(headers)):
                    vals = []
                    for row in body_rows:
                        if col < len(row):
                            m = re.search(r"-?\d+(?:\.\d+)?", row[col])
                            if m:
                                vals.append(float(m.group()))
                    if len(vals) >= 2:
                        numeric_col = col
                        break
                if numeric_col is not None:
                    cats, ys = [], []
                    for row in body_rows[:8]:
                        if numeric_col < len(row):
                            m = re.search(r"-?\d+(?:\.\d+)?", row[numeric_col])
                            if m:
                                cats.append(clean(row[0], 16))
                                ys.append(float(m.group()))
                    if cats:
                        chart = ChartSpec(
                            type="column",
                            categories=cats,
                            series=[SeriesSpec(name=clean(headers[numeric_col], 20), y=ys)],
                            y_title=clean(headers[numeric_col], 20),
                        )
            return "chart" if chart else "table", visual, chart, table

    if any(b.type == BlockType.IMAGE for b in items):
        image = next(b for b in items if b.type == BlockType.IMAGE)
        visual.image_id = image.image_id
        visual.type = "image"
        return "image_text", visual, None, None

    number_texts = [t for t in texts if _NUMBER_RE.search(t)]
    if len(number_texts) >= 3:
        return "kpi", visual, None, None

    if any(b.type == BlockType.QUOTE for b in items):
        return "quote", visual, None, None

    list_items = [b.text for b in items if b.type == BlockType.LIST]
    if len(list_items) >= 3:
        visual.type = _DIAGRAMS[hint % len(_DIAGRAMS)]
        visual.items = [clean(t, 18) for t in list_items[:6]]
        layout = "timeline" if visual.type == "timeline" else "cards"
        return layout, visual, None, None

    if len(texts) >= 3:
        visual.type = _DIAGRAMS[hint % len(_DIAGRAMS)]
        return "statement" if hint % 3 == 0 else "cards", visual, None, None

    return "statement", visual, None, None


def _blocks_from_items(items: list[Any]) -> list[BlockSpec]:
    specs: list[BlockSpec] = []
    for b in items:
        if b.type == BlockType.IMAGE or b.type == BlockType.TABLE:
            continue
        text = clean(b.text, 96)
        if not text:
            continue
        m = re.match(r"^(?:(\d+[()、.]\s*)|第?([一二三四五六七八九十\d]+)[、.])(.*)$", text)
        if m:
            no = m.group(1) or m.group(2)
            body = m.group(3).strip()
        else:
            no, body = "", text
        head = takeaway(body) if len(body) > 34 else ""
        specs.append(
            BlockSpec(
                no=clean(no, 6),
                head=head,
                body=clean(body if head else body, 96),
                evidence=b.evidence,
            )
        )
        if len(specs) >= 5:
            break
    return specs


def _kpi_blocks(items: list[Any]) -> list[BlockSpec]:
    specs: list[BlockSpec] = []
    for b in items:
        m = _NUMBER_RE.search(b.text)
        if not m:
            continue
        token = m.group().strip()
        num = re.match(r"\d+(?:\.\d+)?", token)
        value = num.group() if num else token
        unit = token[len(value) :].strip()
        label = clean(b.text.replace(token, "", 1).strip(" ，,：:。"), 28)
        specs.append(
            BlockSpec(
                value=value,
                unit=unit,
                label=label or "关键指标",
                evidence=b.evidence,
            )
        )
        if len(specs) == 4:
            break
    if len(specs) < 2:
        return _blocks_from_items(items)[:4]
    return specs


def build_plan(
    source: SourceDocument,
    options: dict[str, Any] | None = None,
    profile: TemplateProfile | None = None,
) -> SlidePlan:
    opts = options or {}
    title = clean(opts.get("title") or source.title or "演示文稿", 48)
    subtitle = clean(opts.get("subtitle") or source.subtitle, 72)
    sections = _sections(source)
    all_blocks = [b for s in sections for b in s["blocks"]]

    meta = PlanMeta(
        ratio="16:9",
        language=opts.get("language", "zh"),
        theme=opts.get("theme", "academic_blue"),
        template=opts.get("template", ""),
        template_mode=opts.get("template_mode", "theme"),
        font_cn=opts.get("font_cn") or (profile.fonts.get("minorFont_cn") if profile else "") or "Microsoft YaHei",
        font_en=opts.get("font_en") or (profile.fonts.get("minorFont_en") if profile else "") or "Arial",
        pages_expected=int(opts.get("pages") or 0),
    )

    desired = meta.pages_expected
    if not desired:
        content_units = max(1, sum(max(1, (len(s["blocks"]) + 3) // 4) for s in sections))
        desired = 2 + (1 if len(sections) >= 3 else 0) + content_units + 1
        desired = min(max(desired, 8), 36)

    slides: list[SlideSpec] = []
    slides.append(
        SlideSpec(
            id=1,
            layout="cover",
            title=title,
            subtitle=subtitle,
            takeaway=clean(source.metadata.get("subtitle") or subtitle or title, 46),
            evidence=source.source_path,
            notes="开场：说明文档来源与演示目标",
        )
    )
    if desired >= 6:
        agenda_blocks = [
            BlockSpec(no=f"{i:02d}", head=clean(s["title"], 30), body="")
            for i, s in enumerate(sections, 1)
        ][:8]
        slides.append(
            SlideSpec(
                id=2,
                layout="agenda",
                title="内容概览",
                subtitle=f"共 {min(len(sections), 8)} 个部分",
                takeaway="先给出结构，再逐层展开论证",
                evidence=source.source_path,
                blocks=agenda_blocks,
            )
        )

    hint = 0
    recent: list[str] = []
    for section in sections:
        if len(slides) >= desired - 1:
            break
        items = section["blocks"]
        if not items:
            continue
        if len(sections) >= 3 and len(slides) < desired - 2:
            slides.append(
                SlideSpec(
                    id=len(slides) + 1,
                    layout="section",
                    title=clean(section["title"], 36),
                    subtitle=f"{len(slides) - 1:02d} / {len(sections):02d}",
                    takeaway=takeaway(next((b.text for b in items if b.text), section["title"])),
                    evidence=items[0].evidence,
                    visual=VisualSpec(type=_DIAGRAMS[hint % len(_DIAGRAMS)], items=[clean(b.text, 14) for b in items[:4] if b.text]),
                )
            )
            hint += 1

        for chunk in _chunk(items, 4):
            if len(slides) >= desired - 1:
                break
            layout, visual, chart, table = _layout_for(chunk, hint, charts_enabled=True)
            layout = _avoid_repeat(layout, recent)
            recent.append(layout)
            blocks = _kpi_blocks(chunk) if layout == "kpi" else _blocks_from_items(chunk)
            lead = next((b.text for b in chunk if b.text), section["title"])
            good_lead = not lead.startswith("——") and not re.match(r"^\[?[A-Za-z][^。]{0,60},\s*\d{4}\]", lead)
            slide_title = section["title"] if layout not in ("chart", "table") or not good_lead else takeaway(lead, 34)
            slides.append(
                SlideSpec(
                    id=len(slides) + 1,
                    layout=layout,
                    title=clean(slide_title, 40),
                    subtitle=clean(lead, 60) if layout in ("chart", "table") else "",
                    takeaway=takeaway(lead),
                    evidence=chunk[0].evidence if chunk else source.source_path,
                    blocks=blocks,
                    visual=visual,
                    chart=chart,
                    table=table,
                    budget={"max_bullets": 5, "max_chars_per_body": 96},
                )
            )
            hint += 1

    while len(slides) < desired - 1 and all_blocks:
        chunk = all_blocks[(len(slides) * 3) % max(1, len(all_blocks)) :][:4]
        if not chunk:
            break
        slides.append(
            SlideSpec(
                id=len(slides) + 1,
                layout="statement",
                title=takeaway(chunk[0].text),
                takeaway=takeaway(chunk[0].text),
                evidence=chunk[0].evidence,
                blocks=_blocks_from_items(chunk)[:4],
                visual=VisualSpec(type=_DIAGRAMS[hint % len(_DIAGRAMS)]),
            )
        )
        hint += 1

    conclusion = takeaway(all_blocks[0].text) if all_blocks else title
    slides.append(
        SlideSpec(
            id=len(slides) + 1,
            layout="closing",
            title="结论与下一步",
            subtitle=clean(subtitle or source.source_path, 60),
            takeaway=conclusion,
            evidence=source.source_path,
            blocks=[
                BlockSpec(no="01", head="核心结论", body=clean(conclusion, 72), evidence=source.source_path),
                BlockSpec(no="02", head="后续动作", body="基于原文证据补充责任人与时间表", evidence="待补充"),
            ],
        )
    )

    plan = SlidePlan(meta=meta, slides=slides)
    meta.pages_expected = len(slides)
    return plan


def plan_to_json(plan: SlidePlan, indent: int = 2) -> str:
    return plan.model_dump_json(indent=indent, ensure_ascii=False)


def plan_from_json(data: str | dict[str, Any]) -> SlidePlan:
    obj = json.loads(data) if isinstance(data, str) else data
    return SlidePlan.model_validate(obj)
