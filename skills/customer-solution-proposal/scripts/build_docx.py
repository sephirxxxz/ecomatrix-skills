"""Render a customer proposal from JSON. Requires python-docx."""
import argparse
import json
import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

if __package__:
    from .check_docx import template_cover_issues
else:
    from check_docx import template_cover_issues

DEFAULT_TEMPLATE = Path(__file__).resolve().parents[1] / "assets/proposal-template.docx"
METRIC_REF = re.compile(r"\{\{metric:([^{}\s]+)\}\}")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"JSON 键重复：{key}")
        result[key] = value
    return result


def required_text(data, key):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} 需要非空文本")
    return value


def apply_metric_values(blocks, metrics):
    """Only substitute in customer-visible block text. Keep the evidence in the input."""
    if not isinstance(metrics, dict):
        raise ValueError("metrics 需要按标识组织的记录")

    def display(match):
        key = match[1]
        record = metrics.get(key)
        if not isinstance(record, dict):
            raise ValueError(f"缺少指标记录 {key}")
        return required_text(record, "display")

    def resolve(value):
        if isinstance(value, list):
            return [resolve(item) for item in value]
        if isinstance(value, str):
            result = METRIC_REF.sub(display, value)
            if "{{metric:" in result:
                raise ValueError("指标标记格式错误或 display 中含嵌套引用")
            return result
        return value

    for block in blocks:
        if not isinstance(block, dict):
            raise ValueError("每个正文块需要包含 type 和相应内容")
        for field in ("text", "caption", "source", "note", "headers", "rows"):
            if field in block:
                block[field] = resolve(block[field])


def insert_location(doc):
    """Preserve template cover and appendices by inserting before an explicit marker."""
    markers = [p for p in doc.paragraphs if p.text.strip() == "{{方案正文}}"]
    if len(markers) == 1:
        return markers[0]._p
    body = doc._element.body
    occupied = any(p.text.strip() for p in doc.paragraphs) or doc.tables or body.xpath(".//w:drawing")
    if occupied or markers:
        raise ValueError("有内容的模板请放置一个独立段落 {{方案正文}} 作为插入位置")
    return None


def uses_template_cover(doc, anchor, spec):
    prefix = list(reversed(list(anchor.itersiblings(preceding=True)))) if anchor is not None else []
    option = spec.get("use_template_cover")
    if "use_template_cover" in spec and not isinstance(option, bool):
        raise ValueError("use_template_cover 应为 true 或 false")
    if option is None:
        option = any(Paragraph(p, doc).style.name == "Title"
                     for part in prefix for p in part.iter(qn("w:p")))
    if option:
        # Some custom covers print their identification in the section header or footer.
        section = doc.sections[0]._sectPr
        for ref in section.xpath("./w:headerReference | ./w:footerReference"):
            prefix.append(doc.part.related_parts[ref.get(qn("r:id"))].element)
        issues = template_cover_issues(prefix, spec)
        if issues:
            raise ValueError("请先更新模板副本的封面。 " + " / ".join(issues))
    return option


def add_table(doc, block, table_style=None):
    headers = block.get("headers")
    rows = block.get("rows")
    if not isinstance(headers, list) or not headers or not all(isinstance(c, str) and c.strip() for c in headers):
        raise ValueError("表格 headers 需要非空列名列表")
    if not isinstance(rows, list) or not rows:
        raise ValueError("表格 rows 需要至少一行")
    table = doc.add_table(rows=0, cols=len(headers))
    table.style = table_style or "Table Grid"
    if "column_weights" in block:
        weights = block["column_weights"]
        if not isinstance(weights, list) or len(weights) != len(headers):
            raise ValueError("column_weights 的个数须与表头列数相同")
        if any(type(weight) not in (int, float) or not math.isfinite(weight) or weight <= 0
               for weight in weights):
            raise ValueError("列宽权重须为有限正数")
        table.autofit = False
        width = sum(column.width for column in table.columns)
        total = sum(weights)
        for column, weight in zip(table.columns, weights):
            column.width = round(width * (weight / total))
    for index, values in enumerate([headers, *rows]):
        if not isinstance(values, list) or len(values) != len(headers):
            raise ValueError(f"表格第 {index + 1} 行与列数不一致")
        row = table.add_row()
        if index == 0:
            row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for cell, value in zip(row.cells, values):
            if not isinstance(value, str):
                raise ValueError("表格值需为文本，数字请附单位")
            paragraph = cell.paragraphs[0]
            run = paragraph.add_run(value)
            if table_style is None:
                paragraph.paragraph_format.space_after = Pt(2)
                run.font.size = Pt(10)
                run.bold = index == 0
    return table._tbl


def add_caption(doc, label, block):
    paragraph = doc.add_paragraph(f"{label}　{required_text(block, 'caption')}", "Caption")
    paragraph.paragraph_format.keep_together = True
    for field, prefix in (("source", "来源"), ("note", "口径")):
        if field in block:
            run = paragraph.add_run(f"\n{prefix}　{required_text(block, field)}")
            if "Proposal Note" in doc.styles:
                run.style = "Proposal Note"
    return paragraph


def render(spec_path, template, output):
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    if not isinstance(spec, dict):
        raise ValueError("输入 JSON 须为包含文档信息与 blocks 的对象")
    doc = Document(str(template))
    anchor = insert_location(doc)

    def place(element):
        if anchor is not None:
            anchor.addprevious(element)

    title = required_text(spec, "title")
    version = required_text(spec, "version")
    date = required_text(spec, "date")
    identification = []
    for field, label in (("customer", "提交对象"), ("issuer", "出具单位")):
        if field in spec:
            identification.append(f"{label}　{required_text(spec, field)}")
    details = [version, date]
    if "status" in spec:
        details.append(required_text(spec, "status"))
        doc.core_properties.content_status = spec["status"]
    doc.core_properties.title = title
    doc.core_properties.version = version
    doc.core_properties.author = spec.get("author", spec.get("issuer", ""))
    doc.core_properties.created = doc.core_properties.modified = datetime.now(timezone.utc)
    if not uses_template_cover(doc, anchor, spec):
        place(doc.add_paragraph(title, "Title")._p)
        if identification:
            style = "Proposal Parties" if "Proposal Parties" in doc.styles else "Subtitle"
            place(doc.add_paragraph("\n".join(identification), style)._p)
        place(doc.add_paragraph("　｜　".join(details), "Subtitle")._p)
    blocks = spec.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("blocks 需要包含方案正文")
    apply_metric_values(blocks, spec.get("metrics", {}))
    table_style = required_text(spec, "table_style") if "table_style" in spec else None
    number = {"table": 0, "image": 0}
    for block in blocks:
        kind = block["type"]
        if kind == "heading":
            level = block.get("level", 1)
            if level not in (1, 2):
                raise ValueError("标题层级支持 1 或 2")
            place(doc.add_heading(required_text(block, "text"), level)._p)
        elif kind == "paragraph":
            place(doc.add_paragraph(required_text(block, "text"))._p)
        elif kind in number:
            number[kind] += 1
            if kind == "table":
                p = add_caption(doc, f"表 {number[kind]}", block)
                p.paragraph_format.keep_with_next = True
                place(p._p)
                place(add_table(doc, block, table_style))
            else:
                image_path = spec_path.parent / required_text(block, "path")
                width = float(block.get("width_cm", 14))
                if not 0 < width <= 16:
                    raise ValueError("图片宽度应在 0 至 16 cm 之间")
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.keep_with_next = True
                p.add_run().add_picture(str(image_path), width=Cm(width))
                place(p._p)
                place(add_caption(doc, f"图 {number[kind]}", block)._p)
        else:
            raise ValueError(f"不支持的内容类型 {kind}")
    if anchor is not None:
        anchor.getparent().remove(anchor)
    if output.suffix.lower() != ".docx":
        raise ValueError("输出文件需使用 .docx 后缀")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as folder:
        tmp = Path(folder) / "proposal.docx"
        doc.save(str(tmp))
        # Publish only a complete new version, even with concurrent writers.
        os.link(tmp, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    args = parser.parse_args()
    try:
        render(args.spec, args.template, args.output)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"生成失败：{error}\n")
