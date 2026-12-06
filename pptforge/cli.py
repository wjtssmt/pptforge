"""命令行入口：python -m pptforge <命令>。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .ingest import load_document
from .pipeline import generate
from .plan import build_plan, plan_to_json
from .qa import scan
from .template.inspect import inspect_template


def _json(obj) -> str:
    if hasattr(obj, "model_dump"):
        obj = obj.model_dump(mode="json")
    return json.dumps(obj, ensure_ascii=False, indent=2)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pptforge", description="Word/PDF + PPT 模板 → 完全可编辑的 PPTX")
    sub = parser.add_subparsers(dest="command", required=True)

    g = sub.add_parser("generate", help="生成演示文稿")
    g.add_argument("--source", required=True, help="源文档 .docx / .pdf / .txt")
    g.add_argument("--template", default="", help="PPTX 模板（可选）")
    g.add_argument("--out", default="output.pptx", help="输出 .pptx 路径")
    g.add_argument("--pages", type=int, default=0, help="目标页数，0 表示自动")
    g.add_argument("--title", default="", help="覆盖标题")
    g.add_argument("--subtitle", default="", help="覆盖副标题")
    g.add_argument("--theme", default="academic_blue", help="预设主题：academic_blue/cn_red/tech_dark/healing")
    g.add_argument("--language", default="zh", help="语言：zh / en")
    g.add_argument("--planner", default="rule", help="rule / llm / plan.json 路径")
    g.add_argument("--template-mode", default="theme", choices=["theme", "fill"], help="主题抽取 / 模板外壳填充")
    g.add_argument("--font-cn", default="", help="中文字体")
    g.add_argument("--font-en", default="", help="西文字体")
    g.add_argument("--plan-out", default="", help="同时导出 slide plan JSON")
    g.add_argument("--no-qa-report", action="store_true", help="不写 .qa.json 报告")
    g.add_argument("--strict", action="store_true", help="质检未通过时返回非零退出码")

    i = sub.add_parser("inspect-template", help="分析模板主题与版式")
    i.add_argument("--template", required=True)
    i.add_argument("--out", default="", help="把画像写入 JSON 文件")

    p = sub.add_parser("plan", help="只生成 slide plan，不渲染")
    p.add_argument("--source", required=True)
    p.add_argument("--template", default="")
    p.add_argument("--pages", type=int, default=0)
    p.add_argument("--title", default="")
    p.add_argument("--out", default="")

    v = sub.add_parser("validate", help="扫描已有 PPTX 的可编辑性")
    v.add_argument("--pptx", required=True)
    v.add_argument("--strict", action="store_true")

    s = sub.add_parser("serve", help="启动 HTTP API")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)

    if args.command == "generate":
        options = {
            "pages": args.pages,
            "title": args.title,
            "subtitle": args.subtitle,
            "theme": args.theme,
            "language": args.language,
            "planner": args.planner,
            "template_mode": args.template_mode,
            "font_cn": args.font_cn,
            "font_en": args.font_en,
            "write_qa_report": not args.no_qa_report,
        }
        result = generate(args.source, args.out, args.template or None, options)
        if args.plan_out:
            Path(args.plan_out).write_text(
                json.dumps(result["plan"], ensure_ascii=False, indent=2), encoding="utf-8"
            )
        print(_json(result))
        if args.strict and not result["qa"]["passed"]:
            return 1
        return 0

    if args.command == "inspect-template":
        profile = inspect_template(args.template)
        if args.out:
            Path(args.out).write_text(profile.model_dump_json(indent=2, ensure_ascii=False), encoding="utf-8")
        print(profile.model_dump_json(indent=2, ensure_ascii=False))
        return 0

    if args.command == "plan":
        source = load_document(args.source)
        profile = inspect_template(args.template) if args.template else None
        plan = build_plan(source, {"pages": args.pages, "title": args.title}, profile)
        text = plan_to_json(plan)
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
        print(text)
        return 0

    if args.command == "validate":
        report = scan(args.pptx)
        print(report.model_dump_json(indent=2, ensure_ascii=False))
        return 0 if report.passed or not args.strict else 1

    if args.command == "serve":
        import uvicorn

        uvicorn.run("pptforge.api:app", host=args.host, port=args.port)
        return 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
