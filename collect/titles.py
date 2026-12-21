"""책 제목 맞추기. GenRank에는 책 이름만 있고 ISBN이 없어서 제목으로 맞춘다."""
from __future__ import annotations

import re

import config

_SERIES_WORDS = ("시리즈", "세트", "전집")


def normalize(title: str) -> str:
    """'겨울 이불 :안녕달 그림책' → '겨울이불', '《강아지 똥》' → '강아지똥', '마법천자문 12' → '마법천자문'."""
    t = title.replace("《", "").replace("》", "").replace("「", "").replace("」", "")
    t = re.sub(r"^\(([^)]*)\)\s*", r"\1 ", t.strip())  # 앞머리 괄호는 글자만 남김: '(흔한 남매) 세계사 탐험'
    t = re.split(r"\s[:=\-–]|[:(（\[]", t)[0]  # 부제·괄호 설명 떼기
    for w in _SERIES_WORDS:
        t = t.replace(w, "")
    t = re.sub(r"[^0-9a-zA-Z가-힣]", "", t)
    t = re.sub(r"\d+권?$", "", t)  # 권 번호
    return t.lower()


def same_book(a: str, b: str) -> bool:
    """정규화한 두 제목이 같은 책(또는 같은 시리즈)인가."""
    if not a or not b:
        return False
    if a == b:
        return True
    short, long_ = sorted((a, b), key=len)
    if len(short) >= 4 and long_.startswith(short):
        return True  # 흔한남매 / 흔한남매과학탐험대
    return len(short) >= 5 and short in long_  # 100층짜리집 / 늪100층짜리집


def search_title(name: str) -> str:
    """도서관 검색어: 괄호 설명·'시리즈' 같은 말을 뺀 책 이름."""
    t = re.sub(r"\([^)]*\)", "", name.replace("《", "").replace("》", "")).split(":")[0]
    for w in _SERIES_WORDS:
        t = t.replace(w, "")
    return re.sub(r"\s+", " ", t).strip()


def canonical_keys(keys: list[str]) -> dict[str, str]:
    """같은 시리즈 제목들을 가장 짧은 제목 하나로: 늪100층짜리집·지하100층짜리집 → 100층짜리집."""
    return {k: min((x for x in keys if same_book(x, k)), key=len) for k in keys}


def is_children_book(title: str) -> bool:
    return not any(w in title for w in config.NOT_CHILDREN_WORDS)


def clean_display(title: str) -> str:
    """화면용 제목: 공백 정리, 부제는 남긴다."""
    return re.sub(r"\s+", " ", title.replace(" :", ": ")).strip()
