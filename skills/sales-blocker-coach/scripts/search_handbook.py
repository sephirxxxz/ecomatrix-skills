#!/usr/bin/env python3
"""Search articles in the Markdown edition of the sales handbook."""

import argparse
import json
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


BUNDLED_HANDBOOK = Path(__file__).resolve().parents[1] / "references" / "sales-handbook-250418.md"
VOLUME = re.compile(r"^## (手册\s*\d+.*)$")
ARTICLE = re.compile(r"^### (.+)$")
PAGE = re.compile(r'^\s*<a id="page-(\d+)"')
WORDS = re.compile(r"[\u3400-\u9fff]+|[a-z0-9]+")


@dataclass
class Article:
    title: str
    volume: str
    page: int | None
    lines: list[str] = field(default_factory=list)


def read_articles(path):
    articles = []
    volume = None
    page = None
    current = None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if match := PAGE.match(line):
            page = int(match[1])
            continue
        if line.startswith("## "):
            match = VOLUME.match(line)
            volume = match[1] if match else None
            current = None
        elif volume and (match := ARTICLE.match(line)):
            current = Article(match[1], volume, page)
            articles.append(current)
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
        results.append({"query": query, "candidates": [
            {"article": index + 1, "title": articles[index].title,
             "volume": articles[index].volume, "page": articles[index].page}
            for index in ranked[:limit] if scores[index] > 0
        ]})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handbook", type=Path, nargs="?", default=BUNDLED_HANDBOOK,
                        help="Path to a Markdown handbook (defaults to the bundled 250418 edition)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--query", action="append", help="Search terms, repeat for separate results")
    mode.add_argument("--article", type=int, help="Read the full article by the ID from the search results")
    parser.add_argument("--limit", type=int, default=6, help="Number of candidates per query")
    args = parser.parse_args()

    try:
        articles = read_articles(args.handbook)
    except (OSError, UnicodeError) as error:
        parser.error(str(error))
    if not articles:
        parser.error(f"No handbook articles found in {args.handbook}. Use the bundled edition or a copy with its original headings.")
    if args.article is not None:
        if not 1 <= args.article <= len(articles):
            parser.error(f"Article ID must be between 1 and {len(articles)}")
        article = articles[args.article - 1]
        print(f"# {article.title}\n\n{article.volume} · 原书起始页 {article.page or '未知'}\n")
        print("\n".join(article.lines).strip())
    else:
        if args.limit < 1:
            parser.error("--limit must be positive")
        results = search(articles, args.query, args.limit)
        print(json.dumps({"articles": len(articles), "results": results}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
