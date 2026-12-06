"""统一数据契约：源文档、模板画像、幻灯片计划。

所有模块只通过这些模型交换数据，便于校验、缓存和 LLM 生成。
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class BlockType(str, Enum):
    H1 = "h1"
    H2 = "h2"
    H3 = "h3"
    PARAGRAPH = "paragraph"
    LIST = "list"
    QUOTE = "quote"
    NUMBER = "number"
    TABLE = "table"
    IMAGE = "image"


class ImageAsset(BaseModel):
    id: str
    blob: bytes = b""
    path: str = ""
    width: int = 0
    height: int = 0
    source: str = ""
    page: int = 0


class ContentBlock(BaseModel):
    type: BlockType
    text: str = ""
    level: int = 1
    order: int = 0
    page: int = 0
    bbox: tuple[float, float, float, float] | None = None
    image_id: str = ""
    rows: list[list[str]] = Field(default_factory=list)
    evidence: str = ""


class SourceDocument(BaseModel):
    source_path: str
    source_type: str
    title: str = ""
    subtitle: str = ""
    blocks: list[ContentBlock] = Field(default_factory=list)
    images: list[ImageAsset] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TemplateProfile(BaseModel):
    path: str = ""
    slide_width: int = 12192000
    slide_height: int = 6858000
    colors: dict[str, str] = Field(default_factory=dict)
    fonts: dict[str, str] = Field(default_factory=dict)
    layouts: list[str] = Field(default_factory=list)
    media: list[str] = Field(default_factory=list)
    slide_roles: list[str] = Field(default_factory=list)
    design_tokens: dict[str, Any] = Field(default_factory=dict)


class BlockSpec(BaseModel):
    no: str = ""
    head: str = ""
    body: str = ""
    evidence: str = ""
    value: str = ""
    unit: str = ""
    label: str = ""


class VisualSpec(BaseModel):
    """图片或原生图示。type 取 image / flow / cycle / matrix / pyramid / funnel / timeline / arrow。"""

    type: str = ""
    label: str = ""
    image_id: str = ""
    style: str = ""
    items: list[str] = Field(default_factory=list)


class SeriesSpec(BaseModel):
    name: str = ""
    y: list[float] = Field(default_factory=list)


class ChartSpec(BaseModel):
    type: str = "column"
    categories: list[str] = Field(default_factory=list)
    series: list[SeriesSpec] = Field(default_factory=list)
    y_title: str = ""
    y_max: float | None = None


class TableSpec(BaseModel):
    headers: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)


class SlideSpec(BaseModel):
    id: int
    layout: str
    title: str = ""
    subtitle: str = ""
    takeaway: str = ""
    evidence: str = ""
    blocks: list[BlockSpec] = Field(default_factory=list)
    visual: VisualSpec = Field(default_factory=VisualSpec)
    chart: ChartSpec | None = None
    table: TableSpec | None = None
    quote: str = ""
    attribution: str = ""
    notes: str = ""
    budget: dict[str, Any] = Field(default_factory=dict)


class PlanMeta(BaseModel):
    ratio: str = "16:9"
    language: str = "zh"
    theme: str = "academic_blue"
    template: str = ""
    template_mode: str = "theme"
    font_cn: str = "Microsoft YaHei"
    font_en: str = "Arial"
    pages_expected: int = 0


class SlidePlan(BaseModel):
    meta: PlanMeta = Field(default_factory=PlanMeta)
    slides: list[SlideSpec] = Field(default_factory=list)


class QAIssue(BaseModel):
    level: str = "error"
    code: str = ""
    message: str = ""
    slide: int = 0


class QAReport(BaseModel):
    passed: bool = False
    slides: int = 0
    issues: list[QAIssue] = Field(default_factory=list)
    stats: dict[str, Any] = Field(default_factory=dict)
