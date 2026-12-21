"""AI 답의 책 이름을 도서관 책과 잇는다. 지은이를 AI 답 원문과 대조하고, 헷갈리면 잇지 않는다."""
from __future__ import annotations

import json
from pathlib import Path

from clients import library
from titles import author_names, clean_display, normalize, search_title, series_key, short_author

FIXES = json.loads((Path(__file__).parent / "fixes.json").read_text())
CONTEXT_BEFORE, CONTEXT_AFTER = 60, 90  # AI 답에서 책 이름 앞뒤로 지은이를 찾을 글자 수


def loans_of(doc: dict) -> int:
    return int(doc.get("loan_count") or 0)


def year_of(doc: dict) -> int | None:
    y = str(doc.get("publication_year", ""))
    return int(y) if y.isdigit() else None


def context(name: str, answers: list[str]) -> str:
    """AI 답에서 책 이름 둘레의 글."""
    core = search_title(name)
    out = []
    for text in answers:
        at = text.find(core)
        while at >= 0:
            out.append(text[max(0, at - CONTEXT_BEFORE): at + len(core) + CONTEXT_AFTER])
            at = text.find(core, at + 1)
    return " ".join(out)


def candidates(name: str, fix: dict, pool: list[dict]) -> list[dict]:
    """같은 제목의 도서관 책. 검색 결과(누적 대출)를 먼저, 없으면 이번 인기대출 목록에서 찾는다."""
    want = fix.get("match") or normalize(fix.get("as", name))
    series = fix.get("series") or "시리즈" in name

    def hit(doc: dict) -> bool:
        got = normalize(doc["bookname"])
        return (want in got if series else got == want) and fix.get("author", "") in doc.get("authors", "")

    query = fix.get("search") or {"title": search_title(fix.get("as", name))}
    docs = library("srchBooks", pageNo=1, pageSize=50, **query)["response"].get("docs", [])
    return [d["doc"] for d in docs if hit(d["doc"])] or [d for d in pool if hit(d)]


def resolve(book: dict, answers: list[str], pool: list[dict]) -> str:
    """book에 도서관 정보를 채우고 확인 결과를 돌려준다: 확인 / 지은이 미확인 / 없음 / 사람이 뺌."""
    fix = FIXES.get(book["name"], {})
    book["series"] = bool(fix.get("series") or "시리즈" in book["name"])
    book["found"] = False
    if "none" in fix:
        return f"사람이 뺌: {fix['none']}"
    near = context(book["name"], answers)
    docs = candidates(book["name"], fix, pool)
    if not docs:
        return "없음"
    named = [d for d in docs if any(n in near for n in author_names(d.get("authors", "")))]
    kinds = {short_author(d.get("authors", "")) for d in docs}
    status = "확인" if named or fix else ("지은이 미확인" if len(kinds) > 1 else "제목만 확인(후보 1명)")
    docs = sorted(named or docs, key=loans_of, reverse=True)
    top = docs[0]
    with_year = next((d for d in docs if year_of(d)), top)
    with_image = next((d for d in docs if d.get("bookImageURL")), top)
    if "as" in fix:
        book["said"], book["name"] = book["name"], fix["as"]
    book.update(found=True, year=year_of(with_year), author=short_author(top.get("authors", "")),
                authors=top.get("authors", ""), url=top.get("bookDtlUrl", ""), image=with_image.get("bookImageURL", ""),
                class_no=top.get("class_no", ""), library_title=clean_display(top["bookname"]))
    book["group"] = series_key(book["name"], book["authors"])
    return status


def loan_doc(book: dict, docs: list[dict]) -> dict | None:
    """인기대출 원본 목록에서 이 책(시리즈면 그중 가장 높은 권). 다른 책의 순위를 빌려 오지 않는다."""
    if not book["found"]:
        return None
    fix = FIXES.get(book.get("said") or book["name"], {})
    want = fix.get("match") or normalize(book["name"])
    names = author_names(book["authors"])

    def same(doc: dict) -> bool:
        got = normalize(doc["bookname"])
        # '시리얼'과 '스튜디오시리얼'처럼 표기가 조금 다른 지은이도 같은 사람으로 본다
        return (want in got if book["series"] else got == want) and any(n in doc.get("authors", "") for n in names)

    return min(filter(same, docs), key=lambda d: int(d["ranking"]), default=None)


def loan_rank(book: dict, docs: list[dict]) -> int | None:
    doc = loan_doc(book, docs)
    return int(doc["ranking"]) if doc else None
