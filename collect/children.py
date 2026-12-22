"""어린이 책 가르기. ISBN 부가기호 첫 자리로 가르고, 기호가 빈 책은 근거가 있을 때만 어린이 책으로 본다."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import config
from titles import normalize, short_author

CHECKED = json.loads((Path(__file__).parent / "children_checked.json").read_text())


def symbol(doc: dict) -> str:
    return (doc.get("addition_symbol") or "").strip()[:1]


class ChildrenBooks:
    """받은 인기대출 전체(pool)를 근거로 삼는다. 근거가 없어 뺀 책은 unknown에 남겨 사람이 본다."""

    def __init__(self, pool: list[dict]) -> None:
        self.by_title: dict[tuple, Counter] = defaultdict(Counter)
        self.by_author: dict[str, Counter] = defaultdict(Counter)
        self.by_publisher: dict[str, Counter] = defaultdict(Counter)
        self.unknown: dict[str, tuple] = {}
        for doc in {d["isbn13"]: d for d in pool if symbol(d)}.values():
            author, s = short_author(doc.get("authors", "")), symbol(doc)
            self.by_title[(normalize(doc["bookname"]), author)][s] += 1
            self.by_author[author][s] += 1
            self.by_publisher[doc.get("publisher", "")][s] += 1

    @staticmethod
    def _all_children(counts: Counter, at_least: int) -> bool:
        return sum(counts.values()) >= at_least and not any(counts[s] for s in config.NOT_CHILDREN_SYMBOLS)

    def __call__(self, doc: dict) -> bool:
        if any(w in doc["bookname"] for w in config.NOT_CHILDREN_WORDS):
            return False
        if not doc["isbn13"].startswith(config.BOOK_ISBN_PREFIXES):
            return False  # 자석 놀이판처럼 책 번호가 아닌 상품
        if symbol(doc):
            return symbol(doc) not in config.NOT_CHILDREN_SYMBOLS
        author = short_author(doc.get("authors", ""))
        if doc["isbn13"] in CHECKED["not_children"]:
            return False
        if doc["isbn13"] in CHECKED["children"]:
            return True
        ok = (self._all_children(self.by_title[(normalize(doc["bookname"]), author)], 1)
              or (author and "편집부" not in author and self._all_children(self.by_author[author], 1))
              or (doc.get("publisher") and self._all_children(self.by_publisher[doc["publisher"]], 3)))
        if not ok:
            self.unknown[doc["isbn13"]] = (doc["bookname"], doc.get("authors", ""), doc.get("publisher", ""), doc["ranking"])
        return bool(ok)
