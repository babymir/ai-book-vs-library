"""붙여 넣은 AI 답을 확인할 때 쓰는 책 찾아보기 표: site/data/books.json

실행: python3 collect/paste_index.py   (build.py가 끝나면 자동으로도 돈다. 새 API 호출은 하지 않는다)
책 하나에 이름(n)·지은이(a)·분류 번호(c)·정보나루 주소(u)·대출(r: 나이 → 지역 → [순위, 건수, 권])을 담는다."""
from __future__ import annotations

import json
from pathlib import Path

import config
from build import popular_loans
from children import ChildrenBooks
from match import FIXES
from titles import normalize, short_author
from volumes import Volumes, name_without_number

LOST_FILE = Path(__file__).parent / "not_found.json"


class KnownVolumes(Volumes):
    """권 번호를 이미 받은 자료 안에서만 확인한다(도서 검색을 새로 부르지 않음)."""

    def __call__(self, doc: dict) -> str:
        from volumes import title_number, vol_number
        written, vol = title_number(doc), vol_number(doc)
        if written is not None:
            return str(written)
        return str(vol) if vol is not None and vol <= config.MAX_VOLUME and self._near(doc, vol) else ""


def loan_books(period: tuple[str, str]) -> dict[tuple, dict]:
    """지역·나이별로 많이 빌린 200권에 든 어린이 책. 같은 책의 여러 권은 가장 많이 빌린 권의 순위를 쓴다."""
    books: dict[tuple, dict] = {}
    for age in config.AGE_GROUPS:
        loans = {code or "all": popular_loans(age["library_age"], code, period) for code in config.REGIONS}
        pool = [d for docs in loans.values() for d in docs]
        is_children, volume = ChildrenBooks(pool), KnownVolumes(pool)
        for code, docs in loans.items():
            for d in filter(is_children, docs):
                author = short_author(d.get("authors", ""))
                book = books.setdefault((normalize(d["bookname"]), author), {
                    "n": name_without_number(d), "a": author, "c": d.get("class_no", ""), "u": d.get("bookDtlUrl", ""), "r": {}})
                book["r"].setdefault(age["id"], {}).setdefault(code, [int(d["ranking"]), int(d["loan_count"]), volume(d)])
    return books


def add_ai_books(books: dict[tuple, dict], data: dict) -> None:
    """AI가 이번 주 말한 책 가운데 200권 밖이라 위에 없던 책. 시리즈는 순위만 있고 건수는 비운다."""
    for age in data["ages"]:
        for b in age["ai_books"]:
            key = (normalize(b["name"]), b.get("author", ""))
            if b["found"] and key not in books:
                ranks = {code: [r["ai_rank"][b["key"]], 0, ""] for code, r in age["regions"].items() if b["key"] in r["ai_rank"]}
                books[key] = {"n": b["name"], "a": key[1], "c": b.get("class_no", ""), "u": b.get("url", ""),
                              "r": {age["id"]: ranks} if ranks else {}}


def other_names() -> dict[str, dict]:
    """AI가 다르게 부른 이름 → 바른 이름. wrong은 사람이 확인한 '틀린 이름'."""
    return {normalize(said): {"n": fix["as"], "wrong": bool(fix.get("wrong"))}
            for said, fix in FIXES.items() if isinstance(fix, dict) and "as" in fix and normalize(said) != normalize(fix["as"])}


def lost_names() -> dict[str, str]:
    """AI가 권했지만 세 곳에서 찾지 못한 이름 → AI가 말한 지은이."""
    return {normalize(b["name"]): b["author"] for b in json.loads(LOST_FILE.read_text())["books"]}


def main() -> None:
    data = json.loads(config.OUT_FILE.read_text())
    books = loan_books(tuple(data["meta"]["loan_period"]))
    add_ai_books(books, data)
    config.INDEX_FILE.write_text(json.dumps({"names": other_names(), "lost": lost_names(), "books": list(books.values())}, ensure_ascii=False, separators=(",", ":")))
    print(f"찾아보기 표: 책 {len(books)}종, {config.INDEX_FILE.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
