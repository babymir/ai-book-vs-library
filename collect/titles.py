"""책 제목 다듬기와 시리즈 가르기."""
from __future__ import annotations

import re

import config


def normalize(title: str) -> str:
    """'겨울 이불 :안녕달 그림책' → '겨울이불', '《강아지 똥》' → '강아지똥', '흔한남매 과학 탐험대 3 : 인체' → '흔한남매과학탐험대'."""
    t = re.sub(r"[《》「」『』]", "", title).strip()
    t = re.sub(r"^\(([^)]*)\)\s*", r"\1 ", t)  # 앞머리 괄호는 글자만 남김: '(정승제의) 수학 대모험'
    t = re.split(r"\s[:=\-–]|[:(（\[]", t)[0]  # 부제·괄호 설명 떼기
    t = re.sub(r"시리즈|전집", "", t)
    t = re.sub(r"[^0-9a-zA-Z가-힣ㄱ-ㅎ]", "", t)
    return re.sub(r"(?<=\D)\d+권?$", "", t).lower()  # 끝의 권 번호


def search_title(name: str) -> str:
    """도서관 검색어: 괄호 설명·'시리즈'를 뺀 책 이름."""
    t = re.sub(r"\([^)]*\)|[《》]", "", name).split(":")[0]
    return re.sub(r"\s+", " ", re.sub(r"시리즈|전집", "", t)).strip()


def series_key(title: str, authors: str) -> str:
    """같은 시리즈면 같은 값. config.SERIES에 적은 것만 묶고, 나머지는 제목이 같은 권끼리만 묶는다."""
    key = normalize(title)
    for name, pattern, author in config.SERIES:
        if re.search(pattern, key) and author in (authors or ""):
            return f"시리즈:{name}"
    return key


def series_name(key: str) -> str | None:
    return key.split(":", 1)[1] if key.startswith("시리즈:") else None


def author_names(authors: str) -> set[str]:
    """'글: 권정생 ;그림: 정승각' → {'권정생', '정승각'}."""
    words = re.findall(r"[가-힣]{2,}|[A-Za-z]{3,}", authors or "")
    return {w for w in words if w not in config.AUTHOR_ROLE_WORDS}


def short_author(authors: str) -> str:
    """화면용 지은이: 첫 사람만, 역할 말은 뗀다."""
    first = re.split(r"[;,|]", authors or "")[0]
    first = re.sub(r"\([^)]*\)|\[|\]", "", first)
    first = re.sub(r"^\s*(지은이|글쓴이|글·그림|글·그린이|원작|글|그림|저자)\s*:?\s*", "", first)
    first = re.sub(r"\s+그림과.*$", "", first)
    return re.sub(r"\s*(글·그림|동화|지음|글|그림|지은이|원작|저)\s*$", "", first).strip(" :")


def is_children_book(doc: dict) -> bool:
    """ISBN 부가기호 첫 자리로 어른(0)·청소년(4) 책을 빼고, 학습 문제집은 낱말로 뺀다."""
    if (doc.get("addition_symbol") or "")[:1] in config.NOT_CHILDREN_SYMBOLS:
        return False
    return not any(w in doc["bookname"] for w in config.NOT_CHILDREN_WORDS)


def clean_display(title: str) -> str:
    """화면용 제목: 부제·앞 괄호를 정리한다. '당근 할머니 :안녕달 그림책' → '당근 할머니'."""
    t = re.sub(r"^\(([^)]*)\)\s*", r"\1 ", title.strip())
    t = re.split(r"\s*:|\s=|\s-\s", t)[0]
    return re.sub(r"\s+", " ", t).strip()
