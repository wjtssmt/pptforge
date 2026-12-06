from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt

from pptforge.qa import scan


def test_scan_detects_small_font_and_placeholder(tmp_path: Path):
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    box = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(2))
    run = box.text_frame.paragraphs[0].add_run()
    run.text = "单击此处添加标题" + "长文本" * 20
    run.font.size = Pt(8)
    path = tmp_path / "bad.pptx"
    prs.save(str(path))

    report = scan(path)
    codes = {i.code for i in report.issues}
    assert "FONT_TOO_SMALL" in codes
    assert "PLACEHOLDER_RESIDUE" in codes
    assert report.passed is False
