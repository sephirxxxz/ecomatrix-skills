#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py>=3,<5", "Pillow>=10,<13"]
# ///
"""Check report figure files and list the images and passages to inspect visually."""
import argparse
import csv
import hashlib
import re
import sys
from collections import defaultdict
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
FIGURE_SLOT = re.compile(r"<!--\s*配图\s*(?=[:：]|-->|$)")
HTML_COMMENT = re.compile(r"<!--.*?(?:-->|$)", re.S)


@dataclass
class Placement:
    section: str
    before: str
    line: int
    caption: str


def visible(tokens):
    return "".join(" " if t.type in {"softbreak", "hardbreak"} else t.content
                   for t in tokens if t.type in {"text", "code_inline", "softbreak", "hardbreak"})


def norm(s):
    return " ".join(s.split())


def check_html(html, section, line, errors):
    for match in FIGURE_SLOT.finditer(html):
        marker_line = line + html.count("\n", 0, match.start())
        errors.append(f"report.md:{marker_line} {section} 仍有配图标记，须在原位完成配图")
    active = HTML_COMMENT.sub("", html)
    if re.search(r"<img\b", active, re.I):
        errors.append(f"report.md:{line} {section} 请用独占一行的 Markdown 图片语法引用实图")
    return active.strip()


def scan_report(path):
    tokens = MarkdownIt("commonmark").enable(["table", "strikethrough"]).parse(
        path.read_text(encoding="utf-8-sig"))
    hierarchy = []
    section, before = INTRO, START
    placements = defaultdict(list)
    paragraphs = defaultdict(list)
    caption_paragraphs = set()
    errors = []
    title_seen = False
    has_body = False
    for idx, token in enumerate(tokens):
        line = token.map[0] + 1 if token.map else 0
        if token.type == "heading_open" and token.level == 0:
            level = int(token.tag[1:])
            title = norm(visible(tokens[idx + 1].children))
            if not title_seen and level == 1 and not has_body and not hierarchy:
                title_seen = True
                continue
            hierarchy = [(n, s) for n, s in hierarchy if n < level] + [(level, title)]
            section = " > ".join(s for _, s in hierarchy)
            before = START
        elif token.type == "html_block":
            if check_html(token.content, section, line, errors):
                has_body = True
                before = ""
        elif token.type in {"fence", "code_block", "hr"}:
            has_body = True
            before = ""
        elif token.type == "inline":
            parts = token.children or []
            for part in parts:
                if part.type == "html_inline":
                    check_html(part.content, section, line, errors)
            images = [p for p in parts if p.type == "image"]
            previous = tokens[idx - 1]
            if not images:
                if previous.type != "heading_open" and idx not in caption_paragraphs:
                    paragraph = norm(visible(parts))
                    if paragraph:
                        has_body = True
                        before = paragraph
                        paragraphs[section].append((line, paragraph))
                continue

            has_body = True
            # A standalone image can share its Markdown paragraph with the next-line caption.
            top = previous.type == "paragraph_open" and previous.level == 0
            own_line = parts[0].type == "image" and (
                len(parts) == 1 or parts[1].type in {"softbreak", "hardbreak"})
            caption = ""
            if top and own_line and len(images) == 1:
                caption = norm(visible(parts[2:]))
                if not caption and idx + 3 < len(tokens) and tokens[idx + 2].type == "paragraph_open":
                    following = tokens[idx + 3].children or []
                    candidate = norm(visible(following))
                    if CAPTION.match(candidate) and not any(p.type == "image" for p in following):
                        caption = candidate
                        caption_paragraphs.add(idx + 3)
            for image in images:
                name = unquote(image.attrGet("src") or "")
                placements[name].append(Placement(section, before, line, caption))
            before = caption
    if not has_body:
        errors.append("正文没有可审核的段落或图片")
    return placements, paragraphs, errors


def check_existing_plan(path, placements, paragraphs):
    """Check positive commitments from older reports without requiring any new entries."""
    errors = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t")
        if next(rows, None) != COLUMNS:
            raise ValueError(f"{path} 旧版配图台账的表头不符")
        for line, row in enumerate(rows, 2):
            if not row:
                continue
            if len(row) != len(COLUMNS):
                raise ValueError(f"{path}:{line} 旧版配图台账应有五列")
            section, name, anchor, question, _ = (s.strip() for s in row)
            if name == "-":
                continue
            label = f"旧稿约定 {section} / {name}（{question}）"
            if name in seen:
                errors.append(f"{label} 多个图位共用一路径")
            seen.add(name)
            occurrences = placements.get(name, [])
            if not occurrences:
                errors.append(f"{label} 正文未引用此图")
            elif len(occurrences) == 1:
                pos = occurrences[0]
                anchor = norm(anchor)
                matches = pos.before == START if anchor == START else anchor in pos.before
                if pos.section != section or not matches:
                    errors.append(f"{label} 位置不符，实际在 report.md:{pos.line} {pos.section}")
                elif anchor != START and sum(anchor in text for _, text in paragraphs[section]) > 1:
                    errors.append(f"{label} 上文短句在本节多次出现")
    return errors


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


def check_content_reviews(path, placements):
    """Check that the reviewer recorded an observation, comparison and verdict for each image."""
    if not placements:
        return []
    if not path.is_file():
        return [f"缺少 {path.name} 中的逐图内容审查记录"]

    reviews = defaultdict(list)
    row = None
    review_table = False
    tokens = MarkdownIt("commonmark").enable("table").parse(path.read_text(encoding="utf-8-sig"))
    for token in tokens:
        if token.type == "table_open":
            review_table = False
        elif token.type == "tr_open":
            row = []
        elif token.type == "inline" and row is not None:
            row.append(norm(visible(token.children or [])))
        elif token.type == "tr_close":
            if len(row) == 4 and row[0] == "图片" and row[-1] == "判定":
                review_table = True
            elif review_table and len(row) == 4:
                reviews[row[0]].append(row[1:])
            row = None

    errors = []
    for name in placements:
        entries = reviews[name]
        if len(entries) != 1:
            errors.append(f"{name} 当前稿须有一条实图内容记录，实际 {len(entries)} 条")
            continue
        observation, comparison, verdict = entries[0]
        if not observation.strip("-—… ") or not comparison.strip("-—… "):
            errors.append(f"{name} 缺少图上所见或与正文、证据的核对结果")
        if verdict != "通过":
            errors.append(f"{name} 成图内容判定为「{verdict or '未核'}」")
    return errors


def audit(folder, *, final=False):
    folder = folder.resolve()
    placements, paragraphs, errors = scan_report(folder / "report.md")
    plan = folder / "_evidence/figure-plan.tsv"
    if plan.is_file():
        errors.extend(check_existing_plan(plan, placements, paragraphs))

    print(f"正文图片 {sum(len(group) for group in placements.values())} 处。")
    if placements:
        print("终审图片与正文" if final else "成图内容待审。请按下列位置打开实际图片，对照正文和证据。")
    identical = defaultdict(list)
    for name, occurrences in placements.items():
        asset = Path(name)
        if (asset.parts[:1] != ("figures",) or ".." in asset.parts
                or not (folder / asset).resolve().is_relative_to(folder / "figures")):
            errors.append(f"{name} 须使用报告目录内 figures/ 下的相对路径")
        else:
            try:
                identical[fingerprint(folder / asset)].append(name)
            except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
                errors.append(f"{name} 图片缺失或无法解码：{exc}")
        if len(occurrences) > 1:
            errors.append(f"{name} 正文引用 {len(occurrences)} 次，应为 1 次")
        for pos in occurrences:
            location = f"report.md:{pos.line} {pos.section} / {name}"
            print(f"- {location}")
            if pos.before and pos.before != START:
                print(f"  上文摘录　{pos.before[:200]}")
            print(f"  图注　{pos.caption or '缺少编号图注'}")
            after = next((text for line, text in paragraphs[pos.section] if line > pos.line), "")
            if after:
                print(f"  下文摘录　{after[:200]}")
            caption = CAPTION.match(pos.caption)
            file_number = re.fullmatch(r"fig-(\d+)", asset.stem, re.I)
            if not caption:
                errors.append(f"{location} 请让图片独占一行，下一行附编号图注")
            elif file_number and int(caption[1]) != int(file_number[1]):
                errors.append(f"{location} 图号不符，实际图注为 {caption[0]}")
    for group in identical.values():
        if len(group) > 1:
            errors.append("不同图位的图片内容相同：" + "、".join(group))
    print(f"结构与文件检查发现 {len(errors)} 项问题。")
    for error in errors:
        print(f"- {error}")
    if final:
        findings = check_content_reviews(folder / "_evidence/review.md", placements)
        print(f"逐图审查记录待处理 {len(findings)} 项。")
        for finding in findings:
            print(f"- {finding}")
        errors.extend(findings)
    return 1 if errors else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report_dir", type=Path, help="含 report.md 的报告目录")
    parser.add_argument("--final", action="store_true", help="定稿时同时核对 review.md 中的逐图实读判定")
    args = parser.parse_args()
    try:
        return audit(args.report_dir, final=args.final)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"无法完成配图检查：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
