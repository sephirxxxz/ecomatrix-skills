#!/usr/bin/env python3
"""Prepare a pandoc reference DOCX and post-process generated DOCX.

Usage:
    python3 scripts/make_docx.py style /tmp/ref.docx
    python3 scripts/make_docx.py postprocess report.docx
    python3 scripts/make_docx.py inspect report.docx

Requires: python-docx (pip install python-docx)
"""

import argparse
import re
import sys
from pathlib import Path

try:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
except ImportError as exc:  # pragma: no cover
    print("python-docx is required: pip install python-docx", file=sys.stderr)
    raise SystemExit(1) from exc

FONT = "PingFang SC"
INK = RGBColor(0x0B, 0x0B, 0x0B)
GRAY = RGBColor(0x52, 0x51, 0x4E)
MUTED = RGBColor(0x89, 0x87, 0x81)
MAX_IMAGE_CM = 16.0


def set_run_font(run, size=None, bold=None, color=None, underline=None):
    run.font.name = FONT
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    if underline is not None:
        run.font.underline = underline
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)


def set_style_font(style, size=None, bold=None, color=None):
    style.font.name = FONT
    if size is not None:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)


def set_page_a4(doc):
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(2.4)
        section.right_margin = Cm(2.4)
        section.top_margin = Cm(2.2)
        section.bottom_margin = Cm(2.2)


def add_page_number(doc):
    for section in doc.sections:
        footer = section.footer
        paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in list(paragraph.runs):
            run._element.getparent().remove(run._element)
        run = paragraph.add_run()
        begin = OxmlElement("w:fldChar")
        begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = "PAGE"
        end = OxmlElement("w:fldChar")
        end.set(qn("w:fldCharType"), "end")
        run._r.append(begin)
        run._r.append(instr)
        run._r.append(end)
        set_run_font(run, size=9, color=MUTED)


def style_reference(path: Path):
    doc = Document(str(path))

    normal = doc.styles["Normal"]
    set_style_font(normal, size=10.5, color=INK)
    normal.paragraph_format.line_spacing = 1.45
    normal.paragraph_format.space_after = Pt(6)

    for name in ("Body Text", "First Paragraph", "Compact"):
        if name in doc.styles:
            style = doc.styles[name]
            set_style_font(style, size=10.5, color=INK)
            style.paragraph_format.line_spacing = 1.45
            style.paragraph_format.space_after = Pt(6)

    if "Title" in doc.styles:
        title = doc.styles["Title"]
        set_style_font(title, size=20, bold=True, color=INK)
        title.paragraph_format.space_before = Pt(0)
        title.paragraph_format.space_after = Pt(12)

    if "Subtitle" in doc.styles:
        subtitle = doc.styles["Subtitle"]
        set_style_font(subtitle, size=10.5, color=GRAY)
        subtitle.paragraph_format.space_after = Pt(18)

    heading_sizes = {"Heading 1": 16.5, "Heading 2": 13, "Heading 3": 11.5}
    for name, size in heading_sizes.items():
        if name in doc.styles:
            style = doc.styles[name]
            set_style_font(style, size=size, bold=True, color=INK)
            style.paragraph_format.space_before = Pt(14)
            style.paragraph_format.space_after = Pt(6)
            style.paragraph_format.keep_with_next = True

    set_page_a4(doc)
    add_page_number(doc)
    doc.save(str(path))
    print(f"styled reference: {path}")


def set_cell_shading(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_table_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = borders.find(qn(f"w:{edge}"))
        if element is None:
            element = OxmlElement(f"w:{edge}")
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "C3C2B7")


def set_cell_margins(table):
    tbl_pr = table._tbl.tblPr
    mar = tbl_pr.find(qn("w:tblCellMar"))
    if mar is None:
        mar = OxmlElement("w:tblCellMar")
        tbl_pr.append(mar)
    for side, width in (("top", 40), ("left", 80), ("bottom", 40), ("right", 80)):
        element = mar.find(qn(f"w:{side}"))
        if element is None:
            element = OxmlElement(f"w:{side}")
            mar.append(element)
        element.set(qn("w:w"), str(width))
        element.set(qn("w:type"), "dxa")


def set_repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def set_cant_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    cant.set(qn("w:val"), "true")
    tr_pr.append(cant)


def style_tables(doc):
    for table in doc.tables:
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        set_table_borders(table)
        set_cell_margins(table)
        for r_index, row in enumerate(table.rows):
            set_cant_split(row)
            if r_index == 0:
                set_repeat_header(row)
            for cell in row.cells:
                if r_index == 0:
                    set_cell_shading(cell, "F0EFEC")
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        set_run_font(run, size=9, bold=(r_index == 0))


def style_images(doc):
    for shape in doc.inline_shapes:
        width_cm = shape.width.cm
        if width_cm > MAX_IMAGE_CM:
            ratio = shape.height / shape.width
            shape.width = Cm(MAX_IMAGE_CM)
            shape.height = Cm(MAX_IMAGE_CM * ratio)


def style_captions(doc):
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if paragraph.style.name.startswith("Heading"):
            continue
        if re.match(r"^(表|图)\s*\d", text):
            paragraph.paragraph_format.space_before = Pt(6)
            paragraph.paragraph_format.space_after = Pt(6)
            paragraph.paragraph_format.keep_together = True
            if text.startswith("表"):
                paragraph.paragraph_format.keep_with_next = True
            for run in paragraph.runs:
                set_run_font(run, size=9, color=GRAY)


def style_toc(doc):
    paragraphs = doc.paragraphs
    in_toc = False
    for paragraph in paragraphs:
        if paragraph.style.name.startswith("Heading") and "目录" in paragraph.text:
            in_toc = True
            continue
        if in_toc and paragraph.style.name.startswith("Heading"):
            break
        if not in_toc:
            continue
        p_pr = paragraph._p.pPr
        if p_pr is not None:
            num_pr = p_pr.find(qn("w:numPr"))
            if num_pr is not None:
                p_pr.remove(num_pr)
        paragraph.paragraph_format.left_indent = Cm(0.3)
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(5)
        for run in paragraph.runs:
            r_pr = run._element.rPr
            if r_pr is not None:
                r_style = r_pr.find(qn("w:rStyle"))
                if r_style is not None:
                    r_pr.remove(r_style)
            set_run_font(run, size=10.5, color=INK, underline=False)


def style_title(doc):
    if doc.paragraphs and doc.paragraphs[0].style.name == "Heading 1":
        doc.paragraphs[0].style = doc.styles["Title"]


def postprocess(path: Path):
    doc = Document(str(path))
    set_page_a4(doc)
    style_title(doc)
    style_tables(doc)
    style_images(doc)
    style_captions(doc)
    style_toc(doc)
    add_page_number(doc)
    doc.save(str(path))
    print(f"post-processed: {path}")


def inspect(path: Path):
    doc = Document(str(path))
    print(f"paragraphs={len(doc.paragraphs)} tables={len(doc.tables)} images={len(doc.inline_shapes)}")
    for section in doc.sections:
        print(f"page={section.page_width.cm:.1f}x{section.page_height.cm:.1f}cm")
    for i, paragraph in enumerate(doc.paragraphs[:8]):
        print(f"{i}: {paragraph.style.name!r} {paragraph.text[:60]!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["style", "postprocess", "inspect"])
    parser.add_argument("path", type=Path)
    args = parser.parse_args()

    if not args.path.exists():
        print(f"file not found: {args.path}", file=sys.stderr)
        raise SystemExit(1)

    if args.command == "style":
        style_reference(args.path)
    elif args.command == "postprocess":
        postprocess(args.path)
    else:
        inspect(args.path)


if __name__ == "__main__":
    main()
