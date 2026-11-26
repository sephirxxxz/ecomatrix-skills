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
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
W = "{" + NS["w"] + "}"


def check(path, version=None):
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
        paras = ["".join(t.text or "" for t in p.findall(".//w:t", NS)) for p in root.findall(".//w:p", NS)]
        content = "\n".join(paras)
        if not content.strip():
            issues.append("正文为空")
        if re.search(r"\{\{[^{}]+\}\}|\[(?:TODO|TBD|占位符)\]", content, re.I):
            issues.append("正文存在模板占位符")
        if version and version not in content:
            issues.append(f"正文未找到预期版本 {version}")
        styles = ET.fromstring(z.read("word/styles.xml"))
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
        for name in names:
            if re.fullmatch(r"word/(?:document|header\d+|footer\d+)\.xml", name):
                part = ET.fromstring(z.read(name))
                relfile = "word/_rels/" + posixpath.basename(name) + ".rels"
                ids = {rel.get("Id") for rel in ET.fromstring(z.read(relfile))} if relfile in names else set()
                for node in part.iter():
                    for attr, value in node.attrib.items():
                        if attr.startswith("{" + NS["r"] + "}") and value not in ids:
                            issues.append(f"{name} 引用了未定义的关系 {value}")
    return sorted(set(issues))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("--version")
    args = parser.parse_args()
    try:
        errors = check(args.document, args.version)
    except (OSError, BadZipFile, KeyError, ET.ParseError) as error:
        errors = [str(error)]
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
    print("DOCX 包、正文样式与内部引用检查通过；实际版面须渲染核对。")
