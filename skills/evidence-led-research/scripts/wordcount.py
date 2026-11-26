#!/usr/bin/env python3
"""Count Chinese characters and English words in Markdown files.

Three metrics:
- raw_chars: original Markdown character count
- chinese_chars: CJK unified ideographs
- word_style_count: chinese_chars + English/number word tokens
"""

import argparse
import json
import re
from pathlib import Path

FENCE_RE = re.compile(r"```.*?```", re.S)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


def strip_markup(text: str) -> str:
    text = HTML_COMMENT_RE.sub("", text)
    text = FENCE_RE.sub("", text)
    return text


def section_bounds(lines, pattern: str):
    for i, line in enumerate(lines):
        match = HEADING_RE.match(line)
        if match and re.search(pattern, match.group(2)):
            level = len(match.group(1))
            for j in range(i + 1, len(lines)):
                next_match = HEADING_RE.match(lines[j])
                if next_match and len(next_match.group(1)) <= level:
                    return i, j
            return i, len(lines)
    return None


def remove_section(text: str, pattern: str) -> str:
    lines = text.splitlines(keepends=True)
    bounds = section_bounds(lines, pattern)
    if not bounds:
        return text
    start, end = bounds
    return "".join(lines[:start] + lines[end:])


def count_text(text: str) -> dict:
    chinese = len(re.findall(r"[\u4e00-\u9fff]", text))
    english = len(re.findall(r"[A-Za-z0-9]+", text))
    return {
        "chinese_chars": chinese,
        "english_words": english,
        "word_style_count": chinese + english,
    }


def process(path: Path, exclude_toc: bool, exclude_appendix: bool) -> dict:
    original = path.read_text(encoding="utf-8")
    text = strip_markup(original)
    if exclude_toc:
        text = remove_section(text, r"目录")
    if exclude_appendix:
        text = remove_section(text, r"^附录")
    result = {"file": str(path), "raw_chars": len(original)}
    result.update(count_text(text))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", help="Markdown files to count")
    parser.add_argument("--json", action="store_true", help="Print JSON")
    parser.add_argument("--exclude-toc", action="store_true", help="Exclude the 目录 section")
    parser.add_argument("--exclude-appendix", action="store_true", help="Exclude 附录 sections")
    args = parser.parse_args()

    results = [process(Path(p), args.exclude_toc, args.exclude_appendix) for p in args.files]
    if args.json:
        payload = results if len(results) > 1 else results[0]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    for r in results:
        print(
            f"{r['file']}: raw={r['raw_chars']} "
            f"chinese={r['chinese_chars']} "
            f"english_words={r['english_words']} "
            f"word_style={r['word_style_count']}"
        )


if __name__ == "__main__":
    main()
