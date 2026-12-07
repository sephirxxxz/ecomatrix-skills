#!/usr/bin/env python3
"""Search the bundled Guangzhi and Feng handbooks offline."""

import argparse
import json
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


REFERENCES = Path(__file__).resolve().parents[1] / "references"
HANDBOOKS = {
    "guangzhi": REFERENCES / "sales-handbook-250418.md",
    "feng": REFERENCES / "feng-handbook.md",
}
VOLUME = re.compile(r"^## (手册\s*\d+.*)$")
ARTICLE = re.compile(r"^### (.+)$")
PAGE = re.compile(r'^\s*<a id="page-(\d+)"')
FEISHU_ANCHOR = re.compile(r'^<a id="doxcn\w+"></a>$')
FEISHU_LINK = re.compile(r"^\[飞书原文\]\((https://[^\s)]+)\)$")
WORDS = re.compile(r"[\u3400-\u9fff]+|[a-z0-9]+")


@dataclass
class Article:
    title: str
    volume: str
    page: int | None
    source: str
    number: int
    url: str | None = None
    lines: list[str] = field(default_factory=list)

    @property
    def identifier(self):
        if self.source == "feng":
            return f"feng:{self.number}"
        return self.number


def read_articles(path, source):
    articles = []
    volume = None
    page = None
    current = None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if match := PAGE.match(line):
            page = int(match[1])
            continue
        if FEISHU_ANCHOR.match(line):
            continue
        if line.startswith("## "):
            match = VOLUME.match(line)
            volume = match[1] if match else None
            current = None
        elif volume and (match := ARTICLE.match(line)):
            current = Article(match[1], volume, page, source, len(articles) + 1)
            articles.append(current)
        elif current and (match := FEISHU_LINK.match(line)):
            current.url = match[1]
        elif current and not line.lstrip().startswith("<!--"):
            current.lines.append(line)
    return articles


def terms(text):
    for word in WORDS.findall(unicodedata.normalize("NFKC", text).casefold()):
        if word[0].isascii() or len(word) == 1:
            yield word
        else:
            for index in range(len(word) - 1):
                yield word[index:index + 2]


def search(articles, queries, limit):
    titles = [Counter(terms(article.title)) for article in articles]
    bodies = [Counter(terms("\n".join(article.lines))) for article in articles]
    lengths = [sum(body.values()) for body in bodies]
    mean_length = sum(lengths) / len(articles) or 1
    frequencies = Counter()
    for title, body in zip(titles, bodies):
        frequencies.update(title.keys() | body.keys())

    results = []
    for query in queries:
        weights = {
            term: math.log1p((len(articles) - count + 0.5) / (count + 0.5))
            for term in set(terms(query))
            if (count := frequencies[term])
        }
        scores = []
        for title, body, length in zip(titles, bodies, lengths):
            normalization = 1.2 * (0.25 + 0.75 * length / mean_length)
            scores.append(sum(
                weight * (2.2 * body[term] / (body[term] + normalization) + 2.0 * (term in title))
                for term, weight in weights.items()
            ))
        ranked = sorted(range(len(articles)), key=scores.__getitem__, reverse=True)
        matches = [articles[index] for index in ranked[:limit] if scores[index] > 0]
        candidates = [
            {"article": article.identifier, "source": article.source, "title": article.title,
             "volume": article.volume, "page": article.page, "url": article.url}
            for article in matches
        ]
        results.append({"query": query, "candidates": candidates})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handbook", type=Path, nargs="?",
                        help="Search or read a custom Markdown handbook")
    parser.add_argument("--source", choices=HANDBOOKS,
                        help="Limit to one bundled handbook (search defaults to both)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--query", action="append", help="Search terms, repeat for separate results")
    mode.add_argument("--article", help="Read an article ID from the results, e.g. 42 or feng:42")
    parser.add_argument("--limit", type=int, default=6, help="Number of candidates per query")
    args = parser.parse_args()

    if args.handbook and args.source:
        parser.error("Choose a custom handbook path or --source")

    sources = [args.source] if args.source else list(HANDBOOKS)
    if args.handbook:
        sources = ["custom"]
    if args.article is not None:
        source, separator, number = args.article.rpartition(":")
        if not separator:
            source = sources[0]
        if source not in sources or not re.fullmatch(r"[0-9]+", number):
            parser.error("Use a numeric article ID or a matching source prefix such as feng:42")
        sources = [source]

    articles = []
    for source in sources:
        path = args.handbook or HANDBOOKS[source]
        try:
            source_articles = read_articles(path, source)
        except (OSError, UnicodeError) as error:
            parser.error(str(error))
        if not source_articles:
            parser.error(f"No handbook articles found in {path}. Use a copy with its original headings.")
        articles.extend(source_articles)

    if args.article is not None:
        if not 1 <= int(number) <= len(articles):
            parser.error(f"Article ID must be between 1 and {len(articles)}")
        article = articles[int(number) - 1]
        print(f"# {article.title}\n")
        if article.url:
            print(f"{article.volume} · [飞书原文]({article.url})\n")
        else:
            print(f"{article.volume} · 原书起始页 {article.page or '未知'}\n")
        print("\n".join(article.lines).strip())
    else:
        if args.limit < 1:
            parser.error("--limit must be positive")
        results = search(articles, args.query, args.limit)
        print(json.dumps({"articles": len(articles), "results": results}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
