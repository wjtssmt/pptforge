"""源文档解析：DOCX / PDF / TXT 统一为 SourceDocument。"""

from __future__ import annotations

from pathlib import Path

from ..schema import SourceDocument
from .docx_loader import load_docx
from .pdf_loader import load_pdf
from .text_loader import load_text


def load_document(path: str | Path) -> SourceDocument:
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".docx":
        return load_docx(p)
    if suffix == ".pdf":
        return load_pdf(p)
    if suffix in {".txt", ".md"}:
        return load_text(p)
    raise ValueError(f"不支持的源文件类型: {suffix}；请使用 .docx / .pdf / .txt / .md")


__all__ = ["load_document", "load_docx", "load_pdf", "load_text"]
