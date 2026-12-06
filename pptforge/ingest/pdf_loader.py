"""PDF 解析：基于字号推断标题层级，抽取正文与图片，并保留页码证据。"""

from __future__ import annotations

import re
from pathlib import Path

import pymupdf as fitz

from ..schema import BlockType, ContentBlock, ImageAsset, SourceDocument


def load_pdf(path: str | Path) -> SourceDocument:
    path = Path(path)
    pdf = fitz.open(str(path))
    source = SourceDocument(source_path=str(path), source_type="pdf")
    blocks: list[ContentBlock] = []
    images: list[ImageAsset] = []
    seen_xrefs: set[int] = set()

    for page_no, page in enumerate(pdf, start=1):
        layout = page.get_text("dict")
        page_texts: list[tuple[float, str]] = []
        for block in layout.get("blocks", []):
            if block.get("type") != 0:
                continue
            sizes: list[float] = []
            pieces: list[str] = []
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    txt = span.get("text", "").strip()
                    if not txt:
                        continue
                    pieces.append(txt)
                    sizes.append(float(span.get("size", 10)))
            if not pieces:
                continue
            text = " ".join(pieces)
            size = max(sizes) if sizes else 10.0
            page_texts.append((size, text))

        for size, text in page_texts:
            if text.startswith("——") or re.match(r"^\[?[A-Za-z][^。]{0,60},\s*\d{4}\]", text):
                btype, level = BlockType.QUOTE, 2
            elif size >= 18 and len(text) <= 36 and "：" not in text and ":" not in text:
                btype, level = BlockType.H1, 1
            elif size >= 14.5 and len(text) <= 60:
                btype, level = BlockType.H2, 2
            elif size >= 12:
                btype, level = BlockType.H3, 3
            else:
                btype, level = BlockType.PARAGRAPH, 2
            blocks.append(
                ContentBlock(
                    type=btype,
                    text=text,
                    level=level,
                    order=len(blocks),
                    page=page_no,
                    evidence=f"P{page_no}",
                )
            )

        for img in page.get_images(full=True):
            xref = img[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            try:
                data = pdf.extract_image(xref)
            except Exception:
                continue
            if not data or not data.get("image"):
                continue
            ext = data.get("ext", "png")
            image_id = f"img{len(images) + 1:02d}"
            images.append(
                ImageAsset(
                    id=image_id,
                    blob=data["image"],
                    width=int(data.get("width", 0)),
                    height=int(data.get("height", 0)),
                    source=f"P{page_no}.{ext}",
                    page=page_no,
                )
            )
            blocks.append(
                ContentBlock(
                    type=BlockType.IMAGE,
                    level=2,
                    order=len(blocks),
                    image_id=image_id,
                    page=page_no,
                    evidence=f"P{page_no}",
                )
            )

    source.blocks = blocks
    source.images = images
    source.metadata = {
        "page_count": pdf.page_count,
        "image_count": len(images),
        "author": pdf.metadata.get("author", ""),
        "title": pdf.metadata.get("title", ""),
    }
    first = next((b.text for b in blocks if b.type == BlockType.H1 and b.text), "")
    if not first:
        first = next((b.text for b in blocks if b.text), "")
    subtitle = next(
        (
            b.text for b in blocks
            if b.type == BlockType.PARAGRAPH and 8 <= len(b.text) <= 80
            and sum(0x4E00 <= ord(c) <= 0x9FFF for c in b.text) >= 4
            and not re.match(r"^[A-Za-z][^：:]{0,20}[：:]", b.text)
        ),
        "",
    )
    source.title = source.metadata.get("title") or first
    source.subtitle = subtitle if subtitle != source.title else ""
    pdf.close()
    return source
