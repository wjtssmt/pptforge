"""四重质检：内容契约、文件结构、可编辑性、溢出预算。"""

from __future__ import annotations

from .measure import budget_check, check_plan, est_width, lines_needed
from .validate import scan

__all__ = ["scan", "check_plan", "est_width", "lines_needed", "budget_check"]
