"""原生图表：数据可在 PowerPoint 中「编辑数据」，不使用截图。"""

from __future__ import annotations

from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.util import Emu, Pt

from ..schema import ChartSpec
from .theme import Theme

_CHART_TYPES = {
    "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
    "bar": XL_CHART_TYPE.BAR_CLUSTERED,
    "line": XL_CHART_TYPE.LINE_MARKERS,
    "pie": XL_CHART_TYPE.PIE,
}


def add_native_chart(slide, spec: ChartSpec, x: int, y: int, w: int, h: int, *, theme: Theme):
    if not spec.categories or not spec.series:
        return None
    data = CategoryChartData()
    data.categories = spec.categories
    for s in spec.series:
        data.add_series(s.name, s.y)
    chart_type = _CHART_TYPES.get(spec.type, XL_CHART_TYPE.COLUMN_CLUSTERED)
    chart = slide.shapes.add_chart(chart_type, Emu(int(x)), Emu(int(y)), Emu(int(w)), Emu(int(h)), data).chart
    chart.has_title = False
    chart.has_legend = len(spec.series) > 1 or spec.type == "pie"
    if chart.has_legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
    palette = [theme.primary, theme.accent, theme.neutral]
    for idx, series in enumerate(chart.series):
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = palette[idx % len(palette)]
        if spec.type == "line":
            series.format.line.color.rgb = palette[idx % len(palette)]
    try:
        value_axis = chart.value_axis
        value_axis.has_major_gridlines = True
        value_axis.tick_labels.font.size = Pt(10)
        if spec.y_max:
            value_axis.maximum_scale = spec.y_max
    except (AttributeError, ValueError):
        pass
    return chart
