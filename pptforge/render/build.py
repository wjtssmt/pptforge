"""渲染入口：默认走主题驱动的形状直出；可选模板外壳填充模式。"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.util import Emu

from ..schema import SlidePlan, SourceDocument, TemplateProfile
from ..template.filler import fill_template
from .grid import SLIDE_H, SLIDE_W
from .layouts import LAYOUTS, RenderContext, render_statement
from .theme import Theme

_PLACEHOLDERS = [
    "单击此处添加标题", "单击此处添加正文", "点击输入标题", "点击输入正文",
    "输入标题", "输入正文", "Your Title", "Lorem ipsum",
]


def _replacements(spec) -> dict[str, str]:
    values: dict[str, str] = {}
    for ph in _PLACEHOLDERS:
        values[ph] = spec.title or spec.takeaway
    ordered = [spec.title, spec.takeaway] + [b.head or b.body for b in spec.blocks[:4]]
    values["__ordered__"] = [v for v in ordered if v]  # type: ignore[assignment]
    return values


def build_pptx(
    plan: SlidePlan,
    out_path: str | Path,
    source: SourceDocument | None = None,
    profile: TemplateProfile | None = None,
    template_path: str | Path | None = None,
) -> str:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    if plan.meta.template_mode == "fill" and template_path:
        page_specs: list[tuple[str, dict[str, str]]] = []
        for spec in plan.slides:
            role = "cover" if spec.layout == "cover" else "section" if spec.layout == "section" else "ending" if spec.layout == "closing" else "content"
            page_specs.append((role, _replacements(spec)))
        return fill_template(template_path, out, page_specs)

    prs = Presentation()
    prs.slide_width = Emu(SLIDE_W)
    prs.slide_height = Emu(SLIDE_H)
    blank = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[-1]
    theme = Theme.from_plan(plan.meta, profile)
    ctx = RenderContext(theme=theme, source=source, page_no=0, total=len(plan.slides))

    for idx, spec in enumerate(plan.slides, 1):
        slide = prs.slides.add_slide(blank)
        ctx.page_no = idx
        renderer = LAYOUTS.get(spec.layout, render_statement)
        renderer(slide, spec, ctx)

    prs.core_properties.title = plan.slides[0].title if plan.slides else "演示文稿"
    prs.core_properties.subject = "由 pptforge 生成，全部内容可编辑"
    prs.save(str(out))
    return str(out)
