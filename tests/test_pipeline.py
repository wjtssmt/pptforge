from pathlib import Path

from docx import Document

from pptforge import generate
from pptforge.ingest import load_document
from pptforge.plan import build_plan
from pptforge.render import build_pptx


def _make_docx(path: Path) -> Path:
    doc = Document()
    doc.add_heading("灵巧手寿命预测研究", 0)
    doc.add_paragraph("项目聚焦多自由度灵巧手的结构一体化设计与寿命预测。")
    doc.add_heading("研究背景", level=1)
    doc.add_paragraph("现有寿命模型在 3.2 倍循环负载下预测偏差达到 3.2 倍，难以支撑工程决策。")
    doc.add_paragraph("需要建立跨尺度耦合模型。", style="List Bullet")
    doc.add_paragraph("需要构建寿命实验数据集。", style="List Bullet")
    doc.add_paragraph("需要形成可复用的设计准则。", style="List Bullet")
    table = doc.add_table(rows=3, cols=3)
    table.cell(0, 0).text = "阶段"
    table.cell(0, 1).text = "指标"
    table.cell(0, 2).text = "目标"
    table.cell(1, 0).text = "第一阶段"
    table.cell(1, 1).text = "自由度"
    table.cell(1, 2).text = "19 个"
    table.cell(2, 0).text = "第二阶段"
    table.cell(2, 1).text = "偏差"
    table.cell(2, 2).text = "0.8 倍"
    doc.save(str(path))
    return path


def test_load_docx_and_plan(tmp_path: Path):
    src = _make_docx(tmp_path / "source.docx")
    doc = load_document(src)
    assert doc.title
    assert any(b.rows for b in doc.blocks)
    plan = build_plan(doc, {"pages": 8})
    assert len(plan.slides) == 8
    assert plan.slides[0].layout == "cover"
    assert all(s.takeaway for s in plan.slides)


def test_end_to_end(tmp_path: Path):
    src = _make_docx(tmp_path / "source.docx")
    out = tmp_path / "result.pptx"
    result = generate(src, out, options={"pages": 8, "title": "测试演示"})
    assert Path(result["output"]).exists()
    assert result["pages"] == 8
    assert result["qa"]["slides"] == 8
    assert isinstance(result["qa"]["passed"], bool)


def test_build_pptx_native_objects(tmp_path: Path):
    from pptx import Presentation

    src = _make_docx(tmp_path / "source.docx")
    plan = build_plan(load_document(src), {"pages": 8})
    out = build_pptx(plan, tmp_path / "deck.pptx", load_document(src))
    prs = Presentation(out)
    assert len(prs.slides) == 8
    assert any(shape.has_text_frame for shape in prs.slides[0].shapes)
