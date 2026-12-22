"""권 번호 가르기. 정보나루 vol 칸에는 그 책의 권 번호와 출판사 총서 번호(『긴긴밤』 83)가 섞여 있어,
같은 책의 가까운 권이 함께 있을 때만 권 번호로 본다."""
from __future__ import annotations

import re
from collections import defaultdict

import config
from library_api import library
from titles import clean_display, normalize, search_title, short_author


def book_key(doc: dict) -> tuple[str, str]:
    return normalize(doc["bookname"]), short_author(doc.get("authors", ""))


def vol_number(doc: dict) -> int | None:
    v = str(doc.get("vol", "")).strip()
    return int(v) if v.isdigit() else None


def title_number(doc: dict) -> int | None:
    """제목 끝에 적힌 번호: '똥볶이 할멈 9 - 우리는…' → 9."""
    m = re.search(r"\s(\d{1,2})$", clean_display(doc["bookname"]))
    return int(m.group(1)) if m else None


class Volumes:
    def __init__(self, pool: list[dict]) -> None:
        self.seen: dict[tuple, set[int]] = defaultdict(set)
        self.first: dict[tuple, set[str]] = defaultdict(set)  # 번호 없이 나온 책(뒤에 2권이 나오면 이것이 1권)
        self._add(pool)

    def _add(self, docs: list[dict]) -> None:
        for d in docs:
            number = title_number(d) if title_number(d) is not None else vol_number(d)
            if number is not None:
                self.seen[book_key(d)].add(number)
            else:
                self.first[(book_key(d), d.get("publisher", ""))].add(d["isbn13"])

    def _near(self, doc: dict, vol: int) -> bool:
        others = {v for v in self.seen[book_key(doc)] if v != vol and v <= config.MAX_VOLUME}
        if vol == 2 and self.first[(book_key(doc), doc.get("publisher", ""))] - {doc["isbn13"]}:
            return True
        return any(abs(v - vol) <= config.VOLUME_GAP for v in others) or (vol == 1 and len(others) >= 2)

    def __call__(self, doc: dict) -> str:
        """확인된 권 번호. 확인하지 못하면 빈 글자."""
        written, vol = title_number(doc), vol_number(doc)
        if written is not None:
            return str(written)
        if vol is None or vol > config.MAX_VOLUME:
            return ""
        if not self._near(doc, vol) and vol <= config.VOLUME_SEARCH_MAX:
            found = library("srchBooks", pageNo=1, pageSize=50, title=search_title(clean_display(doc["bookname"])))
            self._add([d["doc"] for d in found["response"].get("docs", [])])
        return str(vol) if self._near(doc, vol) else ""


def name_without_number(doc: dict) -> str:
    name = clean_display(doc["bookname"])
    return re.sub(r"\s\d{1,2}$", "", name) if title_number(doc) is not None else name
