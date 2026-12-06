"""主题：由模板 theme1.xml 或内置预设生成，所有渲染模块统一取色。"""

from __future__ import annotations

import re
from dataclasses import dataclass

from pptx.dml.color import RGBColor

from ..schema import PlanMeta, TemplateProfile

_PRESETS: dict[str, dict[str, str]] = {
    "academic_blue": {
        "primary": "113355", "accent": "C05A1E", "neutral": "5B6470",
        "bg": "F6F7F9", "surface": "FFFFFF", "text": "1F2937", "muted": "6B7280",
    },
    "cn_red": {
        "primary": "9E1F1A", "accent": "C8A45D", "neutral": "5A5A5A",
        "bg": "FBF7F4", "surface": "FFFFFF", "text": "2B2323", "muted": "8A7A72",
    },
    "tech_dark": {
        "primary": "0F172A", "accent": "38BDF8", "neutral": "94A3B8",
        "bg": "F1F5F9", "surface": "FFFFFF", "text": "0F172A", "muted": "64748B",
    },
    "healing": {
        "primary": "3F6B62", "accent": "D08C60", "neutral": "6B7B78",
        "bg": "F7F6F2", "surface": "FFFFFF", "text": "243430", "muted": "7A8B86",
    },
}


def _rgb(value: str) -> RGBColor:
    value = (value or "000000").lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", value):
        return RGBColor(0, 0, 0)
    return RGBColor.from_string(value.upper())


def _luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        return 1.0
    r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.299 * r + 0.587 * g + 0.114 * b


@dataclass
class Theme:
    primary: RGBColor
    accent: RGBColor
    neutral: RGBColor
    bg: RGBColor
    surface: RGBColor
    text: RGBColor
    muted: RGBColor
    font_cn: str = "Microsoft YaHei"
    font_en: str = "Arial"

    @classmethod
    def from_plan(cls, meta: PlanMeta, profile: TemplateProfile | None = None) -> "Theme":
        preset = dict(_PRESETS.get(meta.theme, _PRESETS["academic_blue"]))
        if profile:
            c = profile.colors
            preset["primary"] = c.get("accent1") or c.get("dk2") or preset["primary"]
            preset["accent"] = c.get("accent2") or c.get("accent3") or preset["accent"]
            preset["bg"] = c.get("lt1") or preset["bg"]
            preset["neutral"] = c.get("dk2") or preset["neutral"]
            if c.get("dk1"):
                preset["text"] = c["dk1"]
        if _luminance(preset["bg"]) < 0.32:
            preset["surface"] = "FFFFFF"
            preset["text"] = "FFFFFF" if _luminance(preset["primary"]) < 0.4 else "1F2937"
        return cls(
            primary=_rgb(preset["primary"]),
            accent=_rgb(preset["accent"]),
            neutral=_rgb(preset["neutral"]),
            bg=_rgb(preset["bg"]),
            surface=_rgb(preset["surface"]),
            text=_rgb(preset["text"]),
            muted=_rgb(preset["muted"]),
            font_cn=meta.font_cn or "Microsoft YaHei",
            font_en=meta.font_en or "Arial",
        )

    def color(self, name: str) -> RGBColor:
        return getattr(self, name, self.text)
