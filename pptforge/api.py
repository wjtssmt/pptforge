"""HTTP API：上传 Word/PDF 与模板，直接下载可编辑 PPTX。"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import JSONResponse, Response

from . import __version__
from .pipeline import generate
from .template.inspect import inspect_template

app = FastAPI(title="pptforge API", version=__version__, description="文档 + 模板 → 完全可编辑 PPTX")


def _template_dir() -> Path:
    return Path(os.getenv("PPTFORGE_TEMPLATE_DIR", "templates"))


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/templates")
def templates() -> list[str]:
    folder = _template_dir()
    if not folder.exists():
        return []
    return sorted(str(p) for p in folder.glob("*.pptx"))


@app.post("/inspect-template")
async def inspect(file: UploadFile = File(...)):
    suffix = Path(file.filename or "template.pptx").suffix or ".pptx"
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / f"template{suffix}"
        path.write_bytes(await file.read())
        try:
            profile = inspect_template(path)
        except Exception as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
        return JSONResponse(profile.model_dump(mode="json"))


@app.post("/generate")
async def api_generate(
    source: UploadFile = File(..., description="源文档 .docx / .pdf / .txt"),
    template: UploadFile | None = File(None, description="可选 PPTX 模板"),
    options: str = Form("{}", description="JSON 字符串：pages/title/theme/planner/template_mode 等"),
):
    try:
        opts = json.loads(options or "{}")
    except json.JSONDecodeError as exc:
        return JSONResponse({"error": f"options 不是合法 JSON：{exc}"}, status_code=400)

    suffix = Path(source.filename or "source.docx").suffix.lower()
    if suffix not in {".docx", ".pdf", ".txt", ".md"}:
        return JSONResponse({"error": "仅支持 .docx / .pdf / .txt / .md"}, status_code=400)

    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        src_path = work / f"source{suffix}"
        src_path.write_bytes(await source.read())
        tpl_path = None
        if template is not None:
            tpl_path = work / "template.pptx"
            tpl_path.write_bytes(await template.read())

        out_path = work / "result.pptx"
        try:
            result = generate(src_path, out_path, tpl_path, opts)
            payload = out_path.read_bytes()
        except Exception as exc:
            return JSONResponse({"error": str(exc)}, status_code=422)

        safe_name = quote(f"{(opts.get('title') or '演示文稿')}.pptx")
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{safe_name}",
                "X-PPTFORGE-Pages": str(result["pages"]),
                "X-PPTFORGE-QA": "pass" if result["qa"]["passed"] else "review",
            },
        )
