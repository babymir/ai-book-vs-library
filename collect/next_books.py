"""다 읽은 뒤의 다음 책: 그 책과 함께 많이 빌린 책(정보나루 도서별 이용 분석) 가운데 또래도 많이 빌리고 AI는 말하지 않은 것.

도서별 이용 분석은 책 한 권에 한 번 부른다. 정보나루 하루 한도를 넘지 않게 나이마다 한 번에 NEXT_CALLS권까지만 새로 받고, 나머지는 다음 실행 때 받는다."""
from __future__ import annotations

import urllib.parse

import config
from facts import said_by_ai
from library_api import library
from match import loans_of
from storage import cache_path
from titles import series_key, short_author
from volumes import name_without_number

CO_LOANS = "usageAnalysisList"


def book_id(book: dict) -> str:
    """화면(card.js)도 같은 값으로 찾는다."""
    return f'{book["name"]}|{book.get("author") or ""}'


def key_of(doc: dict) -> str:
    return series_key(doc["bookname"], doc.get("authors", ""))


def borrowed_together(isbn: str) -> list[dict]:
    found = library(CO_LOANS, isbn13=isbn)["response"].get("coLoanBooks", [])
    return [b["book"] for b in found if b.get("book", {}).get("bookname")]


def is_cached(isbn: str) -> bool:
    return cache_path(f"library_{CO_LOANS}", urllib.parse.urlencode([("format", "json"), ("isbn13", isbn)])).exists()


def next_books(age_id: str, regions: dict, pool: list[dict], is_children, volume, marks) -> dict:
    """{책: {나이, 찾아본 판의 ISBN, 다음 책들}}. 화면의 추천 5권에 드는 책부터, 그다음 AI 답에 없던 책, 나머지 순서로 받는다."""
    calls = config.NEXT_CALLS
    by_url: dict[str, dict] = {}
    popular: dict[str, dict] = {}
    for d in pool:
        by_url.setdefault(d["bookDtlUrl"], d)
        best = popular.get(key_of(d))
        if best is None or loans_of(d) > loans_of(best):
            popular[key_of(d)] = d
    rows: dict[str, dict] = {}
    turn: dict[str, int] = {}
    for region in regions.values():
        unsaid = 0
        for r in region["loans"]:
            unsaid += not said_by_ai(r)
            rows[book_id(r)] = r
            order = 2 if said_by_ai(r) else int(unsaid > config.PICKS)
            turn[book_id(r)] = min(order, turn.get(book_id(r), 2))
    out: dict[str, dict] = {}
    for name, row in sorted(rows.items(), key=lambda kv: turn[kv[0]]):
        doc = by_url[row["url"]]
        if not is_cached(doc["isbn13"]):
            if calls <= 0:
                continue
            calls -= 1
        picked: dict[str, dict] = {}
        for other in borrowed_together(doc["isbn13"]):
            key = key_of(other)
            if key not in popular or key == key_of(doc) or key in picked:
                continue
            d = popular[key]
            if not is_children(d) or said_by_ai(marks(d)):
                continue
            picked[key] = {"name": name_without_number(d), "vol": volume(d), "author": short_author(d.get("authors", "")),
                           "class_no": d.get("class_no", ""), "url": d.get("bookDtlUrl", "")}
        if picked:
            out[name] = {"age": age_id, "isbn": doc["isbn13"], "books": list(picked.values())[:config.NEXT_SHOW]}
    return out
