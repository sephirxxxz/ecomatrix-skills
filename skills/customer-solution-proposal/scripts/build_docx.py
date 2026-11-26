"""Render a customer proposal from JSON. Requires python-docx."""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

DEFAULT_TEMPLATE = Path(__file__).resolve().parents[1] / "assets/proposal-template.docx"


def required_text(data, key):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} 需要非空文本")
    return value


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


def add_table(doc, block):
    headers = block.get("headers")
    rows = block.get("rows")
    if not isinstance(headers, list) or not headers or not all(isinstance(c, str) and c.strip() for c in headers):
        raise ValueError("表格 headers 需要非空列名列表")
    if not isinstance(rows, list) or not rows:
        raise ValueError("表格 rows 需要至少一行")
    table = doc.add_table(rows=0, cols=len(headers))
    table.style = "Table Grid"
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
            paragraph.paragraph_format.space_after = Pt(2)
            run = paragraph.add_run(value)
            run.font.size = Pt(10)
            run.bold = index == 0
    return table._tbl


def render(spec_path, template, output):
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    doc = Document(str(template))
    anchor = insert_location(doc)
    def place(element):
        if anchor is not None:
            anchor.addprevious(element)

    title = required_text(spec, "title")
    version = required_text(spec, "version")
    date = required_text(spec, "date")
    doc.core_properties.title = title
    doc.core_properties.version = version
    doc.core_properties.author = spec.get("author", "")
    place(doc.add_paragraph(title, "Title")._p)
    place(doc.add_paragraph(f"{version}　｜　{date}", "Subtitle")._p)
    blocks = spec.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("blocks 需要包含方案正文")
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
            caption = required_text(block, "caption")
            if kind == "table":
                p = doc.add_paragraph(f"表 {number[kind]}　{caption}", "Caption")
                p.paragraph_format.keep_with_next = True
                place(p._p)
                place(add_table(doc, block))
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
                place(doc.add_paragraph(f"图 {number[kind]}　{caption}", "Caption")._p)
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
