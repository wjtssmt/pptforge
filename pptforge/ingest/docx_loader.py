"""DOCX 解析：保留标题层级、列表、表格与内嵌图片。"""

from __future__ import annotations

import io
import re
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from PIL import Image

from ..schema import BlockType, ContentBlock, ImageAsset, SourceDocument

_HEADING_RE = re.compile(r"(heading|标题|title)", re.I)
_LIST_RE = re.compile(r"(list|列表|bullet|number)", re.I)
_QUOTE_RE = re.compile(r"(quote|引用)", re.I)


def _style_level(style_name: str) -> int:
    m = re.search(r"(\d)", style_name)
    return int(m.group(1)) if m else 1


def _image_size(blob: bytes) -> tuple[int, int]:
    try:
        with Image.open(io.BytesIO(blob)) as im:
            return im.size
    except Exception:
        return 0, 0


def load_docx(path: str | Path) -> SourceDocument:
    path = Path(path)
    doc = Document(str(path))
    source = SourceDocument(source_path=str(path), source_type="docx")

    images: list[ImageAsset] = []
    image_ids: set[str] = set()
    for rel in doc.part.rels.values():
        if not rel.reltype.endswith("/image"):
            continue
        blob = rel.target_part.blob
        w, h = _image_size(blob)
        image_id = f"img{len(images) + 1:02d}"
        if image_id in image_ids:
            continue
        image_ids.add(image_id)
        images.append(
            ImageAsset(
                id=image_id,
                blob=blob,
                width=w,
                height=h,
                source=str(rel.target_part.partname),
            )
        )

    blocks: list[ContentBlock] = []
    img_cursor = 0
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            para = Paragraph(child, doc)
            text = para.text.strip()
            style = para.style.name if para.style else ""
            has_drawing = bool(child.findall(".//" + qn("w:drawing")))

            if text:
                if _HEADING_RE.search(style):
                    level = min(3, _style_level(style))
                    btype = {1: BlockType.H1, 2: BlockType.H2, 3: BlockType.H3}[level]
                elif _QUOTE_RE.search(style):
                    btype, level = BlockType.QUOTE, 2
                elif _LIST_RE.search(style) or child.findall(".//" + qn("w:numPr")):
                    btype, level = BlockType.LIST, 2
                else:
                    btype, level = BlockType.PARAGRAPH, 2
                blocks.append(
                    ContentBlock(
                        type=btype,
                        text=text,
                        level=level,
                        order=len(blocks),
                        evidence="正文",
                    )
                )

            # 图片块跟随其所在段落之后，保证阅读顺序正确
            if has_drawing and img_cursor < len(images):
                asset = images[img_cursor]
                blocks.append(
                    ContentBlock(
                        type=BlockType.IMAGE,
                        text="",
                        level=2,
                        order=len(blocks),
                        image_id=asset.id,
                        evidence="原文图片",
                    )
                )
                img_cursor += 1

        elif child.tag == qn("w:tbl"):
            table = Table(child, doc)
            rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
            if any(any(c for c in row) for row in rows):
                blocks.append(
                    ContentBlock(
                        type=BlockType.TABLE,
                        text="",
                        level=2,
                        order=len(blocks),
                        rows=rows,
                        evidence="原文表格",
                    )
                )

    # 未被段落引用的图片追加到末尾，避免素材丢失
    while img_cursor < len(images):
        asset = images[img_cursor]
        blocks.append(
            ContentBlock(
                type=BlockType.IMAGE,
                text="",
                level=2,
                order=len(blocks),
                image_id=asset.id,
                evidence="原文图片",
            )
        )
        img_cursor += 1

    source.blocks = blocks
    source.images = images
    source.metadata = {
        "paragraph_count": sum(1 for b in blocks if b.type == BlockType.PARAGRAPH),
        "table_count": sum(1 for b in blocks if b.type == BlockType.TABLE),
        "image_count": len(images),
        "core_properties": {
            key: str(getattr(doc.core_properties, key, ""))
            for key in ("title", "author", "subject")
            if getattr(doc.core_properties, key, "")
        },
    }
    source.title, source.subtitle = _derive_title(blocks, doc)
    return source


def _derive_title(blocks: list[ContentBlock], doc: Document) -> tuple[str, str]:
    core_title = (doc.core_properties.title or "").strip()
    for b in blocks:
        if b.type == BlockType.H1 and b.text:
            following = next(
                (x.text for x in blocks if x.order > b.order and x.text and x.type == BlockType.PARAGRAPH),
                "",
            )
            return b.text, following[:80]
    head = next((b.text for b in blocks if b.text), "")
    if core_title and core_title not in head:
        return core_title, head[:80]
    return head, ""
