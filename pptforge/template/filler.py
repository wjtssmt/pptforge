"""模板外壳复用：复制模板页的形状与母版主题，只替换文字，不重画版式。

实现要点：
1. 复制 spTree 中的原生形状（文本、形状、图表、图片均保持可编辑）；
2. 重映射图片/图表等关系 ID，避免跨页引用丢失；
3. 复制页面背景与配色，保留模板视觉语言；
4. 最后删除原始页，只留下按新内容重排的成品页。
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn

from .inspect import inspect_template


_PROTECTED = {"目录", "谢谢", "谢谢观看", "thanks", "contents", "agenda"}


def _walk(shapes):
    """递归遍历组合形状中的子形状。"""
    for shape in shapes:
        yield shape
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _walk(shape.shapes)


class TemplateFiller:
    def __init__(self, template_path: str | Path):
        self.template_path = str(template_path)
        self.prs = Presentation(self.template_path)
        self.profile = inspect_template(self.template_path)
        self._original_count = len(self.prs.slides)

    def pick_source(self, role: str) -> int:
        roles = self.profile.slide_roles or ["content"] * self._original_count
        preference = {
            "cover": ["cover_or_end", "section", "content"],
            "section": ["section", "cover_or_end", "content"],
            "content": ["content", "text", "image_text", "gallery"],
            "ending": ["cover_or_end", "content"],
        }.get(role, ["content"])
        for wanted in preference:
            for idx, item in enumerate(roles):
                if item == wanted:
                    return idx
        return 0

    def add_slide_from(self, source_index: int, replacements: dict[str, str] | None = None) -> int:
        source = self.prs.slides[source_index]
        layout = self.prs.slide_layouts[6] if len(self.prs.slide_layouts) > 6 else self.prs.slide_layouts[-1]
        slide = self.prs.slides.add_slide(layout)

        # 清空新建页自动生成的占位符
        for shape in list(slide.shapes):
            el = shape._element
            el.getparent().remove(el)

        src_c_sld = source._element.cSld
        dst_c_sld = slide._element.cSld
        bg = src_c_sld.find(qn("p:bg"))
        if bg is not None:
            old_bg = dst_c_sld.find(qn("p:bg"))
            if old_bg is not None:
                dst_c_sld.remove(old_bg)
            dst_c_sld.insert(0, deepcopy(bg))

        for shape in source.shapes:
            dst_c_sld.spTree.append(deepcopy(shape._element))

        self._remap_relations(source, slide)
        if replacements:
            self._replace_text(slide, replacements)
        return len(self.prs.slides) - 1

    def _remap_relations(self, source, target) -> None:
        mapping: dict[str, str] = {}
        for rel in source.part.rels.values():
            if rel.reltype.endswith("/slideLayout") or rel.reltype.endswith("/notesSlide"):
                continue
            if rel.is_external:
                new_rid = target.part.rels.get_or_add_ext_rel(rel.reltype, rel.target_ref)
            else:
                new_rid = target.part.relate_to(rel.target_part, rel.reltype)
            mapping[rel.rId] = new_rid
        if not mapping:
            return
        rel_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        for el in target._element.iter():
            for attr, value in list(el.attrib.items()):
                if attr.startswith("{" + rel_ns + "}") and value in mapping:
                    el.set(attr, mapping[value])

    @staticmethod
    def _replace_text(slide, replacements: dict[str, str]) -> None:
        ordered = replacements.get("__ordered__") or []
        if ordered:
            frames = []
            for shape in _walk(slide.shapes):
                if shape.has_text_frame and shape.text_frame.text.strip():
                    frames.append((shape, shape.text_frame))
            frames.sort(key=lambda pair: (pair[0].top or 0, pair[0].left or 0))
            used = 0
            for shape, tf in frames:
                original = tf.text.strip()
                if original.lower() in _PROTECTED or len(original) < 2:
                    continue
                value = str(ordered[used % len(ordered)])
                used += 1
                for para in tf.paragraphs:
                    if para.runs:
                        para.runs[0].text = value
                        for run in para.runs[1:]:
                            run.text = ""
                        break
        for shape in _walk(slide.shapes):
            if not shape.has_text_frame:
                continue
            for para in shape.text_frame.paragraphs:
                if not para.runs:
                    continue
                current = "".join(run.text for run in para.runs).strip()
                if current in replacements:
                    new_text = replacements[current]
                    para.runs[0].text = new_text
                    for run in para.runs[1:]:
                        run.text = ""

    def discard_originals(self) -> None:
        sld_id_lst = self.prs.slides._sldIdLst
        for sld_id in list(sld_id_lst)[: self._original_count]:
            self.prs.part.drop_rel(sld_id.rId)
            sld_id_lst.remove(sld_id)
        self._original_count = 0

    def save(self, path: str | Path) -> str:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(str(out))
        return str(out)


def fill_template(
    template_path: str | Path,
    out_path: str | Path,
    page_specs: list[tuple[str, dict[str, str]]],
) -> str:
    """高层封装：按 [(角色, 文本替换表), ...] 生成 template 模式成品。"""
    filler = TemplateFiller(template_path)
    for role, replacements in page_specs:
        filler.add_slide_from(filler.pick_source(role), replacements)
    filler.discard_originals()
    return filler.save(out_path)
