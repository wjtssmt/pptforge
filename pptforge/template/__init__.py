"""PPTX 模板分析：抽取主题色、字体、版式角色与素材清单。"""

from __future__ import annotations

from .filler import TemplateFiller
from .inspect import inspect_template

__all__ = ["inspect_template", "TemplateFiller"]
