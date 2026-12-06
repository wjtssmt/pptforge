"""端到端编排：解析 → 分析 → 规划 → 渲染 → 质检。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .ingest import load_document
from .plan import build_plan, plan_from_json, plan_with_llm
from .qa import check_plan, scan
from .render import build_pptx
from .schema import SlidePlan
from .template.inspect import inspect_template


def generate(
    source_path: str | Path,
    out_path: str | Path = "output.pptx",
    template_path: str | Path | None = None,
    options: dict[str, Any] | None = None,
) -> dict[str, Any]:
    opts = dict(options or {})
    source = load_document(source_path)
    profile = inspect_template(template_path) if template_path else None

    planner = opts.get("planner", "rule")
    if planner == "llm":
        try:
            plan = plan_with_llm(source, opts, profile)
        except Exception as exc:  # 网络/密钥不可用时自动降级，保证离线可用
            opts["_llm_error"] = str(exc)
            plan = build_plan(source, opts, profile)
    elif str(planner).endswith(".json"):
        plan = plan_from_json(Path(planner).read_text(encoding="utf-8"))
    elif isinstance(planner, dict):
        plan = plan_from_json(planner)
    else:
        plan = build_plan(source, opts, profile)

    if template_path:
        plan.meta.template = str(template_path)
    if opts.get("template_mode"):
        plan.meta.template_mode = opts["template_mode"]

    plan_issues = check_plan(plan)
    result_path = build_pptx(plan, out_path, source, profile, template_path)
    report = scan(result_path)

    qa_path = Path(str(out_path)).with_suffix(".qa.json")
    payload = {
        "output": str(result_path),
        "pages": len(plan.slides),
        "layouts": sorted({s.layout for s in plan.slides}),
        "plan": plan.model_dump(mode="json"),
        "plan_issues": [i.model_dump() for i in plan_issues],
        "qa": report.model_dump(mode="json"),
        "llm_error": opts.get("_llm_error", ""),
    }
    if opts.get("write_qa_report", True):
        qa_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        payload["qa_report"] = str(qa_path)
    return payload
