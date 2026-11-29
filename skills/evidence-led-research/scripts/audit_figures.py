#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py>=3,<5", "Pillow>=10,<13"]
# ///
"""Compare planned reader-facing figures with their positions in the Markdown."""
import argparse
import csv
import hashlib
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree

from markdown_it import MarkdownIt
from PIL import Image

INTRO = "@开头"
START = "@节首"
COLUMNS = ["章节", "图片", "紧邻上文", "读者问题或免图理由", "依据"]
CAPTION = re.compile(r"^(?:图\s*|Fig(?:ure)?\.?\s*)(\d+)(?!\d)", re.I)


@dataclass
class Slot:
    section: str
    image: str
    anchor: str
    question: str
    source: str

    def location(self):
        return f"{self.section} / {self.anchor} / {self.image}（{self.question}；{self.source}）"


@dataclass
class Placement:
    section: str
    before: str
    line: int
    caption: str


def read_plan(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t")
        if next(rows, None) != COLUMNS:
            raise ValueError(f"{path} 缺少表头：" + " / ".join(COLUMNS))
        slots = []
        for n, row in enumerate(rows, 2):
            if not row:
                continue
            if len(row) != len(COLUMNS) or not all(s.strip() for s in row):
                raise ValueError(f"{path}:{n} 每项须有五列，包括读者问题或免图理由及依据")
            slot = Slot(*(s.strip() for s in row))
            if slot.image == "-" and slot.anchor != "-":
                raise ValueError(f"{path}:{n} 免图章节的图片、紧邻上文两列均填 -")
            if slot.image != "-" and (slot.anchor == "-" or not slot.image.startswith("figures/")
                                      or ".." in Path(slot.image).parts):
                raise ValueError(f"{path}:{n} 请填写 figures/ 相对路径以及实际落点")
            slots.append(slot)
        if not slots:
            raise ValueError(f"{path} 尚未逐节登记配图需求")
        return slots


def visible(tokens):
    return "".join(" " if t.type in {"softbreak", "hardbreak"} else t.content
                   for t in tokens if t.type in {"text", "code_inline", "softbreak", "hardbreak"})


def norm(s):
    return " ".join(s.split())


def scan_report(path):
    tokens = MarkdownIt("commonmark").enable(["table", "strikethrough"]).parse(
        path.read_text(encoding="utf-8-sig"))
    hierarchy = []
    section, before = INTRO, START
    sections, headings = set(), set()
    placements = defaultdict(list)
    paragraphs = defaultdict(list)
    errors = []
    title_seen = False
    for idx, token in enumerate(tokens):
        if token.type == "heading_open" and token.level == 0:
            level = int(token.tag[1:])
            title = norm(visible(tokens[idx + 1].children))
            if not title_seen and level == 1 and not sections and not hierarchy:
                title_seen = True
                continue
            hierarchy = [(n, s) for n, s in hierarchy if n < level] + [(level, title)]
            section = " > ".join(s for _, s in hierarchy)
            if section in headings:
                errors.append(f"章节路径重复，请区分标题：{section}")
            headings.add(section)
            before = START
        elif token.type == "inline" and tokens[idx - 1].type != "heading_open":
            sections.add(section)
            parts = token.children or []
            images = [p for p in parts if p.type == "image"]
            if images:
                top = tokens[idx - 1].type == "paragraph_open" and tokens[idx - 1].level == 0
                # A sole image can share its Markdown paragraph with the caption on the next line.
                own_line = parts[0].type == "image" and (
                    len(parts) == 1 or parts[1].type in {"softbreak", "hardbreak"})
                caption = ""
                if top and own_line and len(images) == 1:
                    caption = norm(visible(parts[2:]))
                    if not caption and idx + 3 < len(tokens) and tokens[idx + 2].type == "paragraph_open":
                        caption = norm(visible(tokens[idx + 3].children or []))
                for p in images:
                    image_path = unquote(p.attrGet("src") or "")
                    placements[image_path].append(Placement(section, before,
                        token.map[0] + 1 if token.map else 0, caption))
                before = caption
            else:
                before = norm(visible(parts))
                paragraphs[section].append(before)
            if any(p.type == "html_inline" and re.search(r"<img\b", p.content, re.I) for p in parts):
                errors.append(f"{section}：请用独占一行的 Markdown 图片语法登记并核验 HTML 图片")
        elif token.type in {"fence", "code_block", "hr", "html_block"}:
            if token.type == "html_block" and token.content.lstrip().startswith("<!--") and token.content.rstrip().endswith("-->"):
                continue
            sections.add(section)
            before = ""
            if token.type == "html_block" and re.search(r"<img\b", token.content, re.I):
                errors.append(f"{section}：请用独占一行的 Markdown 图片语法登记并核验 HTML 图片")
    return sections, placements, paragraphs, errors


def fingerprint(path):
    if path.suffix.lower() == ".svg":
        if ElementTree.parse(path).getroot().tag != "{http://www.w3.org/2000/svg}svg":
            raise ValueError("SVG 根元素无效")
        return hashlib.sha256(path.read_bytes()).digest()
    with Image.open(path) as im:
        im.verify()
    with Image.open(path) as im:
        pixels = im.convert("RGBA")
        digest = hashlib.sha256(str(pixels.size).encode())
        digest.update(pixels.tobytes())
        return digest.digest()


def audit(folder):
    slots = read_plan(folder / "_evidence/figure-plan.tsv")
    sections, placements, paragraphs, errors = scan_report(folder / "report.md")
    planned_sections = {s.section for s in slots}
    for section in sorted(sections - planned_sections):
        errors.append(f"未判定配图需求：{section}（请按提纲、用户批注和该节正文补登记）")
    for section in sorted(planned_sections - sections):
        errors.append(f"正文缺少已登记的章节：{section}")
    if not sections:
        errors.append("正文没有可审核的章节或导语")
    required = [s for s in slots if s.image != "-"]
    image_counts = Counter(s.image for s in required)
    exempt = Counter(s.section for s in slots if s.image == "-")
    for section in sorted(exempt):
        if exempt[section] != 1 or any(s.section == section for s in required):
            errors.append(f"章节的需图与免图记录冲突或重复：{section}")
    for name in sorted(placements.keys() - image_counts.keys()):
        errors.append(f"正文有未登记图片：{placements[name][0].section} / {name}")
    problems = defaultdict(list)
    identical = defaultdict(list)
    for name, count in image_counts.items():
        if count > 1:
            problems[name].append("多个需求共用同一路径，须逐一核实")
        try:
            identical[fingerprint(folder / name)].append(name)
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
            problems[name].append(f"图片缺失或无法解码：{exc}")
    for group in identical.values():
        if len(group) > 1:
            for name in group:
                problems[name].append("与其他图内容相同：" + "、".join(n for n in group if n != name))
    completed = 0
    for s in required:
        issues = list(problems[s.image])
        occurrences = placements.get(s.image, [])
        if len(occurrences) != 1:
            issues.append(f"正文引用 {len(occurrences)} 次，应为 1 次")
        else:
            pos = occurrences[0]
            anchor_ok = pos.before == START if s.anchor == START else norm(s.anchor) in pos.before
            if s.anchor != START and sum(norm(s.anchor) in p for p in paragraphs[s.section]) > 1:
                issues.append("上文短句在本节多次出现，请按原要求选取唯一定位的短句")
            if pos.section != s.section or not anchor_ok:
                issues.append(f"位置不符，实际在 {pos.section}，正文第 {pos.line} 行")
            caption = CAPTION.match(pos.caption)
            if not caption:
                issues.append("请让图片独占一行，下一行附编号图注")
            file_number = re.fullmatch(r"fig-(\d+)", Path(s.image).stem, re.I)
            if caption and file_number and int(caption[1]) != int(file_number[1]):
                issues.append(f"图号不符，实际图注为 {caption[0]}")
        if issues:
            errors.append(f"{s.location()}：{'；'.join(issues)}")
        else:
            completed += 1
    print(f"配图位置 {completed}/{len(required)}；已登记正文分节 {len(planned_sections & sections)}/{len(sections)}")
    for error in errors:
        print(f"- {error}")
    return 1 if errors else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report_dir", type=Path, help="含 report.md 与 _evidence/figure-plan.tsv 的目录")
    args = parser.parse_args()
    try:
        return audit(args.report_dir)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"无法完成配图审核：{exc}。旧稿请先按原提纲与批注登记各节要求。", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
