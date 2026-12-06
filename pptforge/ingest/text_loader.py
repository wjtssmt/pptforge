"""纯文本 / Markdown 解析，主要用于测试与无 Office 环境。"""

from __future__ import annotations

from pathlib import Path

from ..schema import BlockType, ContentBlock, SourceDocument


def load_text(path: str | Path) -> SourceDocument:
    p = Path(path)
    raw = p.read_text(encoding="utf-8", errors="replace")
    source = SourceDocument(source_path=str(p), source_type="text")
    blocks: list[ContentBlock] = []
    for line in raw.splitlines():
        text = line.strip().lstrip("#").strip()
        if not text:
            continue
        if line.startswith("###"):
            btype, level = BlockType.H3, 3
        elif line.startswith("##"):
            btype, level = BlockType.H2, 2
        elif line.startswith("#"):
            btype, level = BlockType.H1, 1
        elif line.startswith(("- ", "* ", "• ")):
            btype, level = BlockType.LIST, 2
        elif line.startswith(">"):
            btype, level = BlockType.QUOTE, 2
        else:
            btype, level = BlockType.PARAGRAPH, 2
        blocks.append(
            ContentBlock(type=btype, text=text, level=level, order=len(blocks), evidence="文本")
        )
    source.blocks = blocks
    source.title = next((b.text for b in blocks if b.type == BlockType.H1), "")
    source.subtitle = next((b.text for b in blocks if b.type == BlockType.PARAGRAPH), "")
    return source
