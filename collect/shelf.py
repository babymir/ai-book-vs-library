"""찾을 수 없는 책 서가: AI가 지은이까지 말했지만 세 곳에서 같은 이름의 책을 찾지 못한 것과, 대신 빌릴 진짜 책.

목록은 사람이 확인해 not_found.json에 적는다. 화면은 지역·나이 화면(shelf)과 따로 여는 화면(shelf_page) 두 곳에 쓴다."""
from __future__ import annotations

import json
from html import escape
from pathlib import Path
from urllib.parse import quote

import config
from frame import AGE_WORD, day, josa, model_name, Page
from library_api import library
from match import loans_of
from titles import clean_display, short_author

LIST = json.loads((Path(__file__).parent / "not_found.json").read_text())
PATH = "not-found/"
NATIONAL_LIBRARY = "https://www.nl.go.kr/NL/contents/search.do?srchTarget=total&kwd="
PLACES = "도서관 정보나루, 국립중앙도서관, 예스24"


def library_book(want: dict) -> dict:
    """사람이 적어 둔 진짜 책의 도서관 정보. 같은 제목이 여럿이면 가장 많이 빌린 책."""
    docs = [d["doc"] for d in library("srchBooks", pageNo=1, pageSize=20, **want)["response"].get("docs", [])]
    if not docs:
        raise SystemExit(f"not_found.json의 『{want['title']}』을 정보나루에서 찾지 못했습니다. 제목과 지은이를 확인하세요.")
    d = max(docs, key=loans_of)
    return {"name": clean_display(d["bookname"]).split(" :")[0].split(":")[0].strip(), "author": short_author(d["authors"]),
            "class_no": d.get("class_no", ""), "url": d.get("bookDtlUrl", ""), "vol": ""}


def most_borrowed(author: str, index: list[dict], age_id: str, code: str) -> tuple[dict, str] | None:
    """그 지은이의 책 가운데 고른 지역 또래가 가장 많이 빌린 책과 순위. 없으면 전국, 다른 나이 순으로 찾는다."""
    other = next(a for a in AGE_WORD if a != age_id)
    for age, place in ((age_id, code), (age_id, "all"), (other, "all")):
        ranked = [(b["r"][age][place], b) for b in index if b["a"] == author and place in b["r"].get(age, {})]
        if ranked:
            (rank, loans, vol), b = min(ranked, key=lambda x: x[0][0])
            where = config.REGIONS["" if place == "all" else place]
            note = f"{where} {AGE_WORD[age]} 대출 {rank}위" + (f" · {loans:,}건" if loans else "")
            return {"name": b["n"], "author": b["a"], "class_no": b["c"], "url": b["u"], "vol": vol}, note
    return None


def real_row(page: Page, label: str, book: dict, note: str) -> str:
    name = f'<a class="t" href="{escape(book["url"])}" target="_blank" rel="noopener">{page.title(book)}</a>'
    return f'<li><div><small>{label}</small>{name}<small>{escape(book["author"])}{" · " + note if note else ""}</small></div>{page.add(book)}</li>'


def lost_book(page: Page, b: dict, index: list[dict], age_id: str, code: str, first: bool, n: int) -> str:
    ai, author = model_name(b["model"]), b["author"]
    rows = []
    if "maybe" in b:
        rows.append(real_row(page, "혹시 이 책일까요?", library_book(b["maybe"]), ""))
    best = most_borrowed(author, index, age_id, code)
    if best and best[0]["name"] != b.get("maybe", {}).get("title"):
        rows.append(real_row(page, f"{escape(author)} 작가의 진짜 책", *best))
    elif "instead" in b:
        rows.append(real_row(page, f"{escape(author)} 작가의 진짜 책", library_book(b["instead"]), ""))
    said = f'<blockquote>“{escape(b["quote"])}”</blockquote>' if b.get("quote") else ""
    return f'''<article class="lost{" on" if first else ""}" id="lost-{n}"><h3>{escape(b["name"])}</h3>
<p>{ai}{josa(ai, "이", "가")} {escape(author)} 작가의 책이라며 권했습니다.</p>{said}
<p class="basis">{day(b["week"])} 주 답, GenRank.com 질문 {page.ask(b["question"])} · <a class="src" href="{NATIONAL_LIBRARY}{quote(b["name"])}" target="_blank" rel="noopener">국립중앙도서관에서 직접 찾아보기</a></p>
{f'<ul class="rows">{"".join(rows)}</ul>' if rows else ""}</article>'''


def shelf_body(page: Page, index: list[dict], age_id: str, code: str, shown: int | None = None) -> tuple[str, str]:
    """(서가, 서가 밖에 둘 책). shown을 주면 그만큼만 서가에 넣고 나머지 책의 이야기는 따로 돌려준다."""
    books = LIST["books"]
    spines = "".join(f'<li><a href="#lost-{i}"{" class=on" if i == 1 else ""}><span>{escape(b["name"])}</span></a></li>' for i, b in enumerate(books, 1))
    stories = [lost_book(page, b, index, age_id, code, i == 1, i) for i, b in enumerate(books, 1)]
    cut = len(stories) if shown is None else shown
    body = f'''<ul class="spines" aria-label="찾지 못한 책 {len(books)}권">{spines}</ul>
<div class="lost-books" id="lostBooks">{"".join(stories[:cut])}</div>'''
    return body, "".join(stories[cut:])


def shelf(page: Page, index: list[dict], age_id: str, code: str) -> tuple[str, str]:
    """지역 화면의 (서가, 나머지 책 구역). 서가에는 첫 책의 이야기만 두어 빌릴 책 5권이 바로 이어지게 한다.

    나머지 책의 이야기는 화면 뒤쪽 구역에 적어 두고, app.js가 서가 안으로 옮겨 책등을 누르면 그 자리에서 보이게 한다.
    자바스크립트가 꺼져 있으면 책등이 뒤쪽 구역의 그 책으로 옮겨 간다."""
    body, rest = shelf_body(page, index, age_id, code, shown=1)
    top = f'''<section class="shelf" aria-labelledby="shelfTitle"><h2 id="shelfTitle">AI가 권했지만 찾지 못한 책 {len(LIST["books"])}권</h2>
<p>지은이 이름까지 댔지만 도서관 자료 두 곳과 서점 한 곳에서 찾지 못했습니다. 책등을 누르면 AI가 한 말과 대신 빌릴 책이 나옵니다.</p>
{body}
<p class="basis">{day(LIST["checked"])}에 {PLACES}에서 찾았습니다. <a href="{page.link(PATH)}">어떻게 확인했는지 보기</a></p></section>'''
    more = f'''<section class="lost-rest" id="lostRest" aria-labelledby="lostRestTitle"><h2 id="lostRestTitle">찾지 못한 책 나머지 {len(LIST["books"]) - 1}권</h2>
{rest}</section>'''
    return top, more


def shelf_page(data: dict, index: list[dict]) -> tuple[str, str]:
    """서가만 따로 여는 화면. 확인한 방법과 한계를 함께 적는다."""
    page, n = Page(data, PATH), len(LIST["books"])
    main = f'''<section class="hero"><h1>AI가 아이 책으로 권한 {n}권, <em>도서관과 서점 세 곳에서 찾지 못했습니다</em></h1>
<p class="lead">지은이 이름을 대고 줄거리까지 말한 책도 있습니다.</p></section>
<section class="shelf all-open" aria-labelledby="shelfTitle"><h2 id="shelfTitle">찾지 못한 책 서가</h2>
{shelf_body(page, index, "baby", "all")[0]}</section>
<section aria-labelledby="howTitle"><h2 id="howTitle">어떻게 확인했나요</h2>
<ul class="how"><li>{page.genrank("GenRank.com")}이 4주 동안 잰 어린이책 질문 4개의 답에서 책 이름을 모두 모았습니다.</li>
<li>도서관 책과 이어지지 않은 이름을 {PLACES}에서 하나씩 찾았습니다.</li>
<li>AI가 지은이까지 말했고, 세 곳 모두에 같은 이름의 책이 없는 것만 여기에 꽂았습니다.</li>
<li>같은 방법으로 실제 책 15권을 국립중앙도서관에서 찾았을 때는 15권이 모두 나왔습니다.</li></ul>
<p class="basis">{day(LIST["checked"])}에 확인했습니다. 막 나왔거나 도서관에 등록되지 않은 책일 수 있어 ‘없는 책’이라고 단정하지 않습니다. 지은이가 없거나 외국 책을 옮긴 이름일 수 있는 것은 뺐습니다. 실제 책을 아신다면 <a href="https://github.com/babymir/ai-book-vs-library/issues" target="_blank" rel="noopener">알려 주세요</a>. 바로 고치겠습니다.</p>
<p><a href="{page.root}">우리 동네 인기 책 보기</a></p></section>'''
    return PATH, page.html(f"AI가 권했지만 찾지 못한 어린이책 {n}권",
                           f"AI가 지은이까지 대며 권한 어린이책 {n}권을 {PLACES}에서 찾지 못했습니다. AI가 한 말과 대신 빌릴 진짜 책을 봅니다.", main)
