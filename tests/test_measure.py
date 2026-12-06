from pptforge.qa.measure import budget_check, est_width, lines_needed
from pptforge.schema import BlockSpec, PlanMeta, SlidePlan, SlideSpec


def test_est_width_cjk_vs_latin():
    assert est_width("中文", 14) > est_width("ab", 14)


def test_lines_needed():
    assert lines_needed("短", 14, 1000000) == 1
    assert lines_needed("中文" * 40, 14, 1000000) > 1


def test_budget_check_reports_overflow():
    problems: list[str] = []
    budget_check("卡片", "这是一段很长的中文文本" * 8, 14, 500000, 300000, problems)
    assert problems


def test_check_plan_flags_missing_takeaway():
    plan = SlidePlan(
        meta=PlanMeta(),
        slides=[SlideSpec(id=1, layout="statement", title="标题", takeaway="", evidence="", blocks=[BlockSpec(head="要点")])],
    )
    from pptforge.qa.measure import check_plan

    issues = check_plan(plan)
    assert any(i.code == "NO_TAKEAWAY" for i in issues)
