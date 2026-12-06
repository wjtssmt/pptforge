"""可选 LLM 规划器：兼容 OpenAI Chat Completions 接口。"""

from __future__ import annotations

import json
import os
import re
from typing import Any

import requests

from ..schema import SlidePlan, SourceDocument, TemplateProfile
from .planner import build_plan, plan_from_json, plan_to_json

_SYSTEM = """你是专业的演示文稿结构设计师。只输出 JSON，不要输出解释文字。
目标：根据源文档生成可编辑 PPT 的 slide plan。每页一个观点，必须给出 takeaway 和 evidence。
可用 layout: cover, agenda, section, statement, cards, pain, kpi, chart, table, timeline, image_text, comparison, quote, closing。
可用 visual.type: flow, cycle, matrix, pyramid, funnel, timeline, arrow, image, none。
不得编造原文没有的数字；数字只能来自源文档。
输出 JSON 结构与输入示例一致，字段 meta 与 slides 必须存在。"""


def _digest(source: SourceDocument, max_chars: int = 12000) -> str:
    parts: list[str] = []
    for b in source.blocks:
        text = b.text or (f"[表格] {b.rows[:2]}" if b.rows else f"[图片:{b.image_id}]")
        parts.append(f"[{b.type.value}|{b.evidence}] {text}")
    return "\n".join(parts)[:max_chars]


def plan_with_llm(
    source: SourceDocument,
    options: dict[str, Any] | None = None,
    profile: TemplateProfile | None = None,
) -> SlidePlan:
    """调用兼容接口生成 plan；失败时抛出 RuntimeError，由调用方决定是否回退。"""
    opts = options or {}
    api_key = opts.get("api_key") or os.getenv("OPENAI_API_KEY")
    base_url = (opts.get("base_url") or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
    model = opts.get("model") or os.getenv("PPTFORGE_LLM_MODEL") or "gpt-4o-mini"
    if not api_key:
        raise RuntimeError("未配置 OPENAI_API_KEY，无法使用 LLM 规划器")

    fallback = build_plan(source, opts, profile)
    example = json.loads(plan_to_json(fallback))
    user = (
        f"源文档标题：{source.title}\n"
        f"期望页数：{opts.get('pages') or fallback.meta.pages_expected}\n"
        f"语言：{opts.get('language', 'zh')}\n\n"
        "请严格按以下 JSON 结构输出完整 plan（可以改 slides 内容与 layout，但字段结构不变）：\n"
        + json.dumps(example, ensure_ascii=False)
        + "\n\n源文档内容：\n"
        + _digest(source)
    )
    resp = requests.post(
        f"{base_url}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": _SYSTEM},
                {"role": "user", "content": user},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        },
        timeout=int(opts.get("timeout", 120)),
    )
    resp.raise_for_status()
    raw = resp.json()["choices"][0]["message"]["content"]
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M)
    parsed = plan_from_json(raw)
    if not parsed.slides:
        raise RuntimeError("LLM 返回的 plan 中没有 slides")
    parsed.meta.template = opts.get("template", parsed.meta.template)
    parsed.meta.template_mode = opts.get("template_mode", parsed.meta.template_mode)
    parsed.meta.pages_expected = len(parsed.slides)
    return parsed
