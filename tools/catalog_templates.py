"""批量扫描模板目录，产出只读风格目录（不复制模板素材）。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pptforge.template.inspect import inspect_template


def main() -> None:
    ap = argparse.ArgumentParser(description="批量分析 PPTX 模板风格")
    ap.add_argument("root", help="模板所在目录，递归扫描")
    ap.add_argument("out", help="输出 JSON 路径")
    ap.add_argument("--limit", type=int, default=0, help="最多处理文件数，0 表示全部")
    args = ap.parse_args()

    root = Path(args.root)
    files = sorted(root.rglob("*.pptx"))
    if args.limit:
        files = files[: args.limit]

    entries = []
    for idx, path in enumerate(files, 1):
        item = {
            "path": str(path.relative_to(root)),
            "size_mb": round(path.stat().st_size / 1024 / 1024, 2),
        }
        try:
            profile = inspect_template(path)
            item.update(
                {
                    "slides": profile.design_tokens.get("slide_count"),
                    "colors": {k: profile.colors.get(k) for k in ("accent1", "accent2", "dk1", "lt1")},
                    "fonts": profile.fonts,
                    "roles": profile.design_tokens.get("role_distribution"),
                    "media_count": profile.design_tokens.get("media_count"),
                    "ratio": profile.design_tokens.get("ratio"),
                }
            )
        except Exception as exc:
            item["error"] = str(exc)
        entries.append(item)
        if idx % 20 == 0:
            print(f"已分析 {idx}/{len(files)} 个模板", flush=True)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps({"count": len(entries), "templates": entries}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"完成：{len(entries)} 个模板 → {out}")


if __name__ == "__main__":
    main()
