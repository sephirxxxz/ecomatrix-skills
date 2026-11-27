"""Check structure and package integrity of a proposal; use a renderer for layout."""
import argparse
import posixpath
import re
import sys
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
      "cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"}
W = "{" + NS["w"] + "}"
PLACEHOLDER = re.compile(r"\{\{[^{}]+\}\}|\[(?:TODO|TBD|占位符)\]", re.I)
STORY = re.compile(r"word/(?:document|header\d+|footer\d+|footnotes|endnotes)\.xml")
VERSION_TOKEN = r"[vV]?[0-9][A-Za-z0-9_.+-]*"
LABELED_VERSION = re.compile(
    rf"(?:^|[\s|｜])(?:当前版本|本文档版本|本文件版本|文档版本|版本号?)\s*[:：]?\s*({VERSION_TOKEN})"
)
DATED_SUBTITLE = re.compile(r"^([^|｜]+?)\s*[|｜]\s*\d{4}[-/.年]")
SOURCE_VERSION_FIELD = re.compile(r"^(?:(?:依据|所据|引用|来源)\s*[:：]?\s*(?:《|(?:项目)?主方案)|主方案版本)")


def paragraph_text(paragraph):
    text = []
    for item in paragraph.iter():
        if item.tag == W + "t":
            text.append(item.text or "")
        elif item.tag in (W + "br", W + "tab", W + "cr"):
            text.append(" ")
    return "".join(text)


def exact_version(version):
    return re.compile(r"(?<![\w.-])" + re.escape(version) + r"(?![\w-]|\.\w)", re.ASCII)


def has_document_version(text, version):
    expected = exact_version(version)
    return any(expected.search(field) for field in re.split(r"[\n|｜]", text)
               if not SOURCE_VERSION_FIELD.match(field.lstrip()))


def cover_version_issues(paragraphs, version):
    if not re.fullmatch(VERSION_TOKEN, version):
        return []
    issues = []
    for text in paragraphs:
        # A line headed by the current document's version field identifies the cover.
        # A line citing the source proposal may legitimately contain another version.
        label = LABELED_VERSION.match(text.strip())
        if label and label[1].rstrip(".") != version:
            issues.append(f"封面标注版本 {label[1]} 与预期 {version} 不符")
    return issues


def template_cover_issues(parts, spec):
    """Check the existing cover before using it as the only visible identification."""
    paragraphs = [paragraph_text(p) for part in parts for p in part.iter(W + "p")]
    cover = "\n".join(paragraphs)
    compact_cover = "".join(cover.split())
    issues = cover_version_issues(paragraphs, spec["version"])
    for field in ("title", "customer", "issuer", "status", "date"):
        if field in spec and "".join(spec[field].split()) not in compact_cover:
            issues.append(f"模板封面未找到 {field} 的值 {spec[field]}")
    if not has_document_version(cover, spec["version"]):
        issues.append(f"模板封面未找到完整版本 {spec['version']}")
    return issues


def style_ids(styles, name):
    matches = set()
    for style in styles.findall("w:style", NS):
        label = style.find("w:name", NS)
        if label is not None and label.get(W + "val", "").lower() == name:
            matches.add(style.get(W + "styleId"))
    return matches


def front_matter_text(body, styles, subtitle_styles):
    """Read identification fields up to the generated title block or a body boundary."""
    def is_heading(element):
        level = element.find("w:pPr/w:outlineLvl", NS)
        return level is not None and level.get(W + "val") != "9"

    heading_styles = {style.get(W + "styleId") for style in styles.findall("w:style", NS) if is_heading(style)}
    for p in body.iter(W + "p"):
        style = p.find("w:pPr/w:pStyle", NS)
        style_id = style.get(W + "val") if style is not None else None
        page_before = p.find("w:pPr/w:pageBreakBefore", NS)
        if (style_id in heading_styles or is_heading(p)
                or (page_before is not None and page_before.get(W + "val") not in ("0", "false", "off"))):
            break
        text = paragraph_text(p).strip()
        yield text
        if ((style_id in subtitle_styles and DATED_SUBTITLE.match(text))
                or p.find('.//w:br[@w:type="page"]', NS) is not None
                or p.find(".//w:lastRenderedPageBreak", NS) is not None
                or p.find("w:pPr/w:sectPr", NS) is not None):
            break


def caption_issues(body, styles):
    """The generator uses separate consecutive series for captioned figures and tables."""
    issues = []
    caption_styles = style_ids(styles, "caption")
    seen = {"图": 0, "表": 0}
    for paragraph in body.findall("w:p", NS):
        style = paragraph.find("w:pPr/w:pStyle", NS)
        if style is None or style.get(W + "val") not in caption_styles:
            continue
        title = paragraph_text(paragraph).strip()
        label = re.match(r"^([图表])\s*([0-9]+)(?=\s|$)", title)
        if not label:
            issues.append(f"题注未使用连续图表编号：{title[:40]}")
            continue
        kind, value = label.groups()
        seen[kind] += 1
        if int(value) != seen[kind]:
            issues.append(f"题注次序不符：应为{kind} {seen[kind]}，读到{kind} {value}")
    counts = {"表": len(body.findall("w:tbl", NS)), "图": len(body.findall("w:p/.//pic:pic", NS))}
    for kind, count in counts.items():
        if count != seen[kind]:
            issues.append(f"正文{kind}数量为 {count}，对应编号题注为 {seen[kind]}")
    return issues


def check(path, version=None, numbered_captions=False):
    issues = []
    with ZipFile(path) as z:
        if z.testzip():
            return ["文档压缩包校验失败"]
        names = set(z.namelist())
        for name in names:
            if name.endswith((".xml", ".rels")):
                ET.fromstring(z.read(name))
            if not name.endswith(".rels"):
                continue
            folder = posixpath.dirname(posixpath.dirname(name))
            for rel in ET.fromstring(z.read(name)):
                if rel.get("TargetMode") == "External":
                    continue
                target = unquote(rel.get("Target", "").split("#")[0])
                if target and posixpath.normpath(posixpath.join(folder, target)).lstrip("/") not in names:
                    issues.append(f"失效的内部引用 {name} → {target}")
        root = ET.fromstring(z.read("word/document.xml"))
        body = root.find("w:body", NS)
        if body is None or not paragraph_text(body).strip():
            issues.append("正文为空")
        styles = ET.fromstring(z.read("word/styles.xml"))
        if numbered_captions and body is not None:
            issues.extend(caption_issues(body, styles))
        ids = {s.get(W + "styleId") for s in styles.findall("w:style", NS)}
        for tag in ("pStyle", "rStyle", "tblStyle"):
            for el in root.findall(".//w:" + tag, NS):
                if el.get(W + "val") not in ids:
                    issues.append(f"引用未定义样式 {el.get(W + 'val')}")
        for i, table in enumerate(root.findall(".//w:tbl", NS), 1):
            rows = table.findall("w:tr", NS)
            if not rows or not any(row.findall("w:tc", NS) for row in rows):
                issues.append(f"表 {i} 缺少行或单元格")
        bookmarks = {el.get(W + "name") for el in root.findall(".//w:bookmarkStart", NS)}
        for el in root.findall(".//w:hyperlink", NS):
            anchor = el.get(W + "anchor")
            if anchor and anchor not in bookmarks:
                issues.append(f"失效的正文书签 {anchor}")
        for field in root.findall(".//w:instrText", NS) + root.findall(".//w:fldSimple", NS):
            instruction = field.get(W + "instr") or field.text or ""
            target = re.match(r'\s*(?:REF|PAGEREF)\s+"?([\w-]+)', instruction, re.I)
            if target and target[1] not in bookmarks:
                issues.append(f"失效的交叉引用 {target[1]}")
        visible = []
        numeric_version = version and re.fullmatch(VERSION_TOKEN, version)
        for name in sorted(names):
            if not STORY.fullmatch(name):
                continue
            part = root if name == "word/document.xml" else ET.fromstring(z.read(name))
            content = "\n".join(paragraph_text(p) for p in part.findall(".//w:p", NS))
            if PLACEHOLDER.search(content):
                issues.append(f"{name} 存在模板占位符")
            if numeric_version and name.startswith(("word/header", "word/footer")):
                for value in LABELED_VERSION.findall(content):
                    if value.rstrip(".") != version:
                        issues.append(f"{name} 标注版本 {value} 与预期 {version} 不符")
            visible.append(content)
            relfile = "word/_rels/" + posixpath.basename(name) + ".rels"
            ids = {rel.get("Id") for rel in ET.fromstring(z.read(relfile))} if relfile in names else set()
            for node in part.iter():
                for attr, value in node.attrib.items():
                    if attr.startswith("{" + NS["r"] + "}") and value not in ids:
                        issues.append(f"{name} 引用了未定义的关系 {value}")
        if version:
            if not has_document_version("\n".join(visible), version):
                issues.append(f"文档可见文字中未找到完整版本 {version}")
            subtitles = style_ids(styles, "subtitle")
            if body is not None:
                issues.extend(cover_version_issues(front_matter_text(body, styles, subtitles), version))
            for paragraph in root.findall(".//w:p", NS):
                style = paragraph.find("w:pPr/w:pStyle", NS)
                if style is not None and style.get(W + "val") in subtitles:
                    text = paragraph_text(paragraph).strip()
                    match = DATED_SUBTITLE.match(text)
                    if match and match[1].strip() != version:
                        issues.append(f"封面版本行 {match[1].strip()} 与预期 {version} 不符")
            if "docProps/core.xml" in names:
                props = ET.fromstring(z.read("docProps/core.xml"))
                declared = props.findtext("cp:version", namespaces=NS)
                if declared and declared != version:
                    issues.append(f"文档属性版本 {declared} 与预期 {version} 不符")
    return sorted(set(issues))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("--version")
    parser.add_argument("--numbered-captions", action="store_true",
                        help="检查正文图表全部采用“图 n / 表 n”连续编号的稿件")
    args = parser.parse_args()
    try:
        errors = check(args.document, args.version, args.numbered_captions)
    except (OSError, BadZipFile, KeyError, ET.ParseError) as error:
        errors = [str(error)]
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
    print("DOCX 结构及所选版本、题注检查通过。版面与内容请按出稿说明复核。")
