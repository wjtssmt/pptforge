"""16:9 栅格常量：所有坐标均用 EMU，禁止散落魔法数。"""

EMU_PER_INCH = 914400
SLIDE_W = int(13.333 * EMU_PER_INCH)  # 12192000
SLIDE_H = int(7.5 * EMU_PER_INCH)  # 6858000
MARGIN_X = int(0.62 * EMU_PER_INCH)
MARGIN_Y = int(0.48 * EMU_PER_INCH)
CONTENT_W = SLIDE_W - 2 * MARGIN_X
COLS = 12
GUTTER = int(0.14 * EMU_PER_INCH)
COL_W = (CONTENT_W - (COLS - 1) * GUTTER) / COLS
ROW_UNIT = int(0.12 * EMU_PER_INCH)
TITLE_H = int(0.78 * EMU_PER_INCH)
BODY_TOP = MARGIN_Y + TITLE_H + int(0.18 * EMU_PER_INCH)
FOOTER_Y = SLIDE_H - MARGIN_Y - int(0.22 * EMU_PER_INCH)


def span(cols: int) -> int:
    """跨 cols 栏的宽度。"""
    return int(cols * COL_W + (cols - 1) * GUTTER)


def col_x(index: int) -> int:
    """第 index 栏（0 基）的起始 x。"""
    return int(MARGIN_X + index * (COL_W + GUTTER))
