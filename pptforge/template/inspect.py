"""只读分析 PPTX 模板，输出 TemplateProfile。不会修改模板文件。"""

from __future__ import annotations

import re
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

from pptx import Presentation

from ..schema import TemplateProfile

_NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
}
_COVER_RE = re.compile(r"(封面|目录|contents| agenda|谢谢|thanks|结束|thank you)", re.I)
_SECTION_RE = re.compile(r"(第[一二三四五六七八九十\d]+[章节部分篇]|chapter|section)", re.I)


def _theme_tokens(path: Path) -> tuple[dict[str, str], dict[str, str]]:
    colors: dict[str, str] = {}
    fonts: dict[str, str] = {}
    try:
        with zipfile.ZipFile(path) as zf:
            names = [n for n in zf.namelist() if n.startswith("ppt/theme/theme") and n.endswith(".xml")]
            if not names:
                return colors, fonts
            root = ET.fromstring(zf.read(names[0]))
    except (OSError, zipfile.BadZipFile, ET.ParseError):
        return colors, fonts

    scheme = root.find(".//a:clrScheme", _NS)
    if scheme is not None:
        for child in scheme:
            tag = child.tag.split("}")[-1]
            c = child.find("a:srgbClr", _NS)
            if c is not None:
                val = c.get("val")
            else:
                c = child.find("a:sysClr", _NS)
                val = (c.get("lastClr") or c.get("val")) if c is not None else None
            if val and re.fullmatch(r"[0-9a-fA-F]{6}", val):
                colors[tag] = val.upper()

    font_scheme = root.find(".//a:fontScheme", _NS)
    if font_scheme is not None:
        for group in ("majorFont", "minorFont"):
            node = font_scheme.find(f"a:{group}", _NS)
            if node is None:
                continue
            latin = node.find("a:latin", _NS)
            ea = node.find("a:ea", _NS)
            if latin is not None and latin.get("typeface"):
                fonts[f"{group}_en"] = latin.get("typeface", "")
            if ea is not None and ea.get("typeface"):
                fonts[f"{group}_cn"] = ea.get("typeface", "")
    return colors, fonts


def _slide_role(text: str, picture_count: int, shape_count: int, max_font: float) -> str:
    if _COVER_RE.search(text) or (max_font >= 36 and shape_count <= 12):
        return "cover_or_end"
    if _SECTION_RE.search(text):
        return "section"
    if picture_count >= 3 and len(text) < 120:
        return "gallery"
    if picture_count >= 1:
        return "image_text"
    if len(text) > 220:
        return "text"
    return "content"


def inspect_template(path: str | Path) -> TemplateProfile:
    p = Path(path)
    prs = Presentation(str(p))
    colors, fonts = _theme_tokens(p)
    media: list[str] = []
    try:
        with zipfile.ZipFile(p) as zf:
            media = [n for n in zf.namelist() if n.startswith("ppt/media/")]
    except (OSError, zipfile.BadZipFile):
        pass

    roles: list[str] = []
    font_sizes: Counter[int] = Counter()
    text_counts: list[int] = []
    pic_counts: list[int] = []
    for slide in prs.slides:
        texts: list[str] = []
        pics = 0
        local_max = 0.0
        for shape in slide.shapes:
            if shape.shape_type == 13:
                pics += 1
            if shape.has_text_frame and shape.text_frame.text.strip():
                texts.append(shape.text_frame.text.strip())
                for para in shape.text_frame.paragraphs:
                    for run in para.runs:
                        if run.font.size:
                            size = int(round(run.font.size.pt))
                            font_sizes[size] += 1
                            local_max = max(local_max, size)
        roles.append(_slide_role(" ".join(texts), pics, len(slide.shapes), local_max))
        text_counts.append(len(texts))
        pic_counts.append(pics)

    profile = TemplateProfile(
        path=str(p),
        slide_width=prs.slide_width,
        slide_height=prs.slide_height,
        colors=colors,
        fonts=fonts,
        layouts=[layout.name for layout in prs.slide_layouts],
        media=media,
        slide_roles=roles,
        design_tokens={
            "slide_count": len(prs.slides),
            "media_count": len(media),
            "avg_text_shapes": round(sum(text_counts) / max(1, len(text_counts)), 2),
            "avg_pictures": round(sum(pic_counts) / max(1, len(pic_counts)), 2),
            "dominant_font_sizes": [size for size, _ in font_sizes.most_common(6)],
            "role_distribution": dict(Counter(roles)),
            "ratio": "16:9" if prs.slide_width * 9 >= prs.slide_height * 16 else "4:3",
        },
    )
    return profile
