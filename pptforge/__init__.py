"""pptforge：把 Word/PDF + PPT 模板变成完全可编辑的演示文稿。"""

__version__ = "0.1.0"

from .pipeline import generate

__all__ = ["generate", "__version__"]
