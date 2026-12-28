"""모든 화면이 함께 쓰는 틀: 주소, 화면별 제목·설명·공유 그림, GenRank 링크, 대출 카드, 바닥글.

- 화면별 title·description·og:image: Page.html()
- 책 옆 GenRank 질문 링크: Page.asked(), 측정 주와 출처 줄: Page.basis()"""
from __future__ import annotations

import datetime as dt
import json
from html import escape
from pathlib import Path
from urllib.parse import quote

import config
from titles import normalize

SITE_DIR = config.OUT_FILE.parent.parent
SITE_URL = "https://babymir.github.io/ai-book-vs-library/"
REPO_URL = "https://github.com/babymir/ai-book-vs-library"
FONT_URL = "https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"
BASE_CSS = (Path(__file__).parent / "base.css").read_text()   # 색·글꼴 기본 값. 첫 HTML에 그대로 넣는다
HOME = ("all", "school")   # 첫 화면으로 쓸 지역·나이
PLACE = {"all": "all", "11": "seoul", "21": "busan", "22": "daegu", "23": "incheon", "24": "gwangju", "25": "daejeon",
         "26": "ulsan", "29": "sejong", "31": "gyeonggi", "32": "gangwon", "33": "chungbuk", "34": "chungnam",
         "35": "jeonbuk", "36": "jeonnam", "37": "gyeongbuk", "38": "gyeongnam", "39": "jeju"}
AGE_WORD = {"baby": "0~5세 아이", "school": "초등학생"}
AGE_BUTTON = {"baby": "0~5세", "school": "초등학생"}
# GenRank 질문 → (이 사이트의 화면 주소, 책 옆에 적는 짧은 이름)
QUESTIONS = {"books-children-best-general": ("question/picture-book/", "그림책"),
             "books-children-best-general-3": ("question/korean-picture-book/", "한국 창작 그림책"),
             "books-children-best-general-2": ("question/must-read/", "필독서"),
             "books-children-best-general-4": ("question/learning-comic/", "학습만화")}
SHARE_DIR = SITE_DIR / "share"            # share_images.py가 만든 화면별 공유 그림
SHARE_MADE = SHARE_DIR / "made.json"      # 그 그림을 어느 자료로 만들었는지
MODELS = [("anthropic/", "Claude"), ("google/gemini", "Gemini"), ("openai/", "ChatGPT"),
          ("serpapi/google-ai-overview", "구글 AI 개요"), ("serpapi/google-ai-mode", "구글 AI 모드"),
          ("serpapi/bing", "빙 코파일럿"), ("serpapi/naver-ai-mode", "네이버 AI탭"),
          ("serpapi/naver-ai-overview", "네이버 AI 브리핑")]


def model_name(model_id: str) -> str:
    return next((name for prefix, name in MODELS if model_id.startswith(prefix)), model_id)


def models(ids: list[str]) -> str:
    return ", ".join(model_name(m) for m in ids)


def josa(word: str, with_final: str, without: str) -> str:
    """받침에 따라 조사를 고른다: 『눈아이』는 / 『다판다 편의점』은."""
    code = ord(word[-1]) - 0xAC00
    return with_final if 0 <= code < 11172 and code % 28 else without


def day(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.month}월 {d.day}일"


def place_path(code: str, age: str) -> str:
    return "" if (code, age) == HOME else f"{PLACE[code]}/{age}/"


def share_name(path: str) -> str:
    return (path.strip("/").replace("/", "-") or "home") + ".png"


def share_image(path: str, built: str) -> str:
    """화면에 맞는 공유 그림. 없거나 지난 자료로 만든 그림이면 공통 그림을 쓴다."""
    fresh = SHARE_MADE.exists() and json.loads(SHARE_MADE.read_text()).get("built") == built
    return f"share/{share_name(path)}" if fresh and (SHARE_DIR / share_name(path)).exists() else "share.png"


def book_path(name: str, author: str) -> str:
    return f"book/{normalize(name)}-{normalize(author) or '지은이모름'}/"


class Page:
    """한 화면. root는 이 화면에서 사이트 뿌리로 가는 상대 주소."""

    def __init__(self, data: dict, path: str) -> None:
        self.meta, self.path = data["meta"], path
        self.root = "../" * path.count("/") or "./"

    def link(self, path: str) -> str:
        return self.root + quote(path)

    # ---------- 조각 ----------
    def genrank(self, text: str = "GenRank.com 어린이책 측정") -> str:
        return f'<a class="src" href="{config.GENRANK_BOOKS_PAGE}" target="_blank" rel="noopener">{text}</a>'

    @staticmethod
    def questions(age: dict) -> str:
        """그 나이에 물은 질문 이름. 누르면 GenRank의 질문 페이지가 열린다."""
        return ", ".join(f'<a class="src" href="{config.GENRANK_QUESTION_PAGE.format(slug=q["slug"])}" target="_blank" rel="noopener">‘{escape(q["text"])}’</a>'
                         for q in age["questions"])

    @staticmethod
    def ask(slug: str) -> str:
        """책 바로 옆에 붙는 GenRank 질문 링크."""
        return (f'<a class="src" href="{config.GENRANK_QUESTION_PAGE.format(slug=slug)}" target="_blank" rel="noopener">'
                f'{QUESTIONS[slug][1]}</a>')

    def asked(self, age: dict, book: dict | None = None) -> str:
        """AI가 말한 책은 그 책이 나온 질문으로, 아니면 그 나이에 물은 질문 모두로 잇는다."""
        slugs = {x["question"] for x in book["by"]} if book else {q["slug"] for q in age["questions"]}
        return "GenRank.com 질문 " + ", ".join(self.ask(q["slug"]) for q in age["questions"] if q["slug"] in slugs)

    def basis(self, age: dict) -> str:
        weeks, (start, end) = self.meta["weeks"], self.meta["loan_period"]
        return (f'AI 답 {age["answers"]}개: {day(weeks[0])}~{day(weeks[-1])} 주 {len(weeks)}번 측정, {self.genrank("GenRank.com")} 질문 {self.questions(age)}. '
                f'대출: {day(start)}~{day(end)}, <a class="src" href="https://www.data4library.kr" target="_blank" rel="noopener">도서관 정보나루</a>.')

    def next_day(self) -> str:
        """다음 자료를 올리는 월요일. GenRank의 주는 일요일에 바뀐다."""
        d = dt.date.fromisoformat(self.meta["week"]) + dt.timedelta(days=8)
        return f"{d.month}월 {d.day}일"

    def cover(self, book: dict, cls: str) -> str:
        blank = f'<span class="{cls} blank" aria-hidden="true">{escape(book["name"])}</span>'
        if not book.get("image"):
            return blank
        src = escape(book["image"].replace("http:", "https:", 1))
        return f'<img class="{cls}" src="{src}" alt="" loading="lazy" referrerpolicy="no-referrer" data-name="{escape(book["name"])}">'

    @staticmethod
    def title(book: dict) -> str:
        vol = f' <b class="vol">{book["vol"]}권</b>' if book.get("vol") else ""
        return f'{escape(book["name"])}{vol}'

    def title_link(self, book: dict) -> str:
        return f'<a class="t" href="{self.link(book_path(book["name"], book.get("author", "")))}">{self.title(book)}</a>'

    @staticmethod
    def add(book: dict) -> str:
        keep = {k: book.get(k) or "" for k in ("name", "vol", "author", "class_no", "url")}
        vol = f' {keep["vol"]}권' if keep["vol"] else ""
        return (f'<button type="button" class="add" aria-pressed="false" aria-label="『{escape(keep["name"])}』{vol} 대출 카드에 적기" '
                f"data-book='{escape(json.dumps(keep, ensure_ascii=False))}'>담기</button>")

    # ---------- 뼈대 ----------
    def html(self, title: str, description: str, main: str) -> str:
        url = SITE_URL + quote(self.path)
        return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE_URL}{share_image(self.path, self.meta["built"])}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#24513c">
<link rel="icon" href="{self.root}icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{FONT_URL}">
<style>
{BASE_CSS}</style>
<link rel="stylesheet" href="{self.root}style.css">
</head>
<body>
<header class="bar"><a class="brand" href="{self.root}">AI가 권한 책, 우리 아이들이 빌린 책</a><a class="card-link" href="#card">대출 카드 <b id="cardCount">0</b></a></header>
<div class="notice" id="notice" role="status"></div>
<div class="shell" data-root="{self.root}" data-week="{self.meta["week"]}" data-built="{self.meta["built"]}">
<main id="main">
{main}
</main>
{self.card()}
</div>
{self.foot()}
<script src="{self.root}card.js"></script>
<script src="{self.root}card_image.js"></script>
<script src="{self.root}paste_match.js"></script>
<script src="{self.root}paste.js"></script>
<script src="{self.root}app.js"></script>
</body>
</html>
'''

    def card(self) -> str:
        return '''<aside class="card" id="card" aria-label="대출 카드">
<button type="button" class="card-bar" id="cardBar" aria-expanded="false" aria-controls="cardBody"><span>대출 카드 <b id="cardBarCount">0</b></span><span class="last" id="cardLast"></span><span class="open" id="cardOpen">펼치기</span></button>
<div class="card-body" id="cardBody">
<h2>대출 카드</h2>
<p class="card-hint" id="cardHint">마음에 드는 책의 ‘담기’를 누르면 여기에 적힙니다. 빌린 날에는 반납일을 적어 두고, 다 읽은 책에 도장을 찍으면 AI가 말하지 않은 다음 책이 나옵니다.</p>
<div class="due" id="cardDue" hidden><button type="button" id="dueStart">오늘 빌렸어요</button><label id="dueDate">반납일 <input type="date" id="dueInput"></label><button type="button" id="dueDone">반납했어요</button><p id="dueText" role="status"></p></div>
<table><thead><tr><th scope="col">책 이름과 분류 번호</th><th scope="col">읽은 날</th></tr></thead><tbody id="cardRows">''' + '<tr class="empty"><td></td><td></td></tr>' * 4 + '''</tbody></table>
<p class="card-sum" id="cardSum" hidden></p>
<div class="card-next" id="cardNext" hidden></div>
<div class="card-actions" id="cardActions" hidden><button type="button" id="cardSend" class="primary">가족에게 보내기</button><button type="button" id="cardImage">그림으로 저장</button><button type="button" id="cardPrint">인쇄</button><button type="button" id="cardClear">비우기</button></div>
<p class="card-msg" id="cardMsg" role="status"></p>
<noscript><p class="card-msg">대출 카드는 자바스크립트를 켜야 쓸 수 있습니다. 책 목록은 그대로 볼 수 있습니다.</p></noscript>
</div>
</aside>'''

    def foot(self) -> str:
        m = self.meta
        places = "".join(f'<li>{config.REGIONS["" if c == "all" else c]} ' + " ".join(
            f'<a href="{self.link(place_path(c, a)) }">{AGE_BUTTON[a]}</a>' for a in AGE_BUTTON) + "</li>" for c in PLACE)
        return f'''<footer class="foot">
<nav aria-label="지역별 화면" id="places"><ul class="places">{places}</ul></nav>
<p><b>출처: <a href="{config.GENRANK_BOOKS_PAGE}" target="_blank" rel="noopener">GenRank.com</a></b> (AI 답 측정, 방법 {m["methodology"]}) · <a href="https://www.data4library.kr" target="_blank" rel="noopener">도서관 정보나루</a> (공공도서관 대출 기록) · 자료 갱신 {m["built"]}</p>
<details><summary>어떻게 셌나요</summary><ul>
<li>‘AI 답에 없음’은 {m["genrank_books_name"]} 질문에 {len(m["weeks"])}주 동안 나온 답 모두에서 책 이름을 찾지 못했다는 뜻입니다. 다르게 물으면 나올 수도 있습니다. 권 번호만 다르거나 같은 시리즈·자매 책이 나왔으면 ‘없음’으로 세지 않습니다.</li>
<li>대출 순위와 건수는 정보나루 인기대출 {m["loan_fetch"]}권에 적힌 값 그대로입니다. 같은 시리즈는 가장 많이 빌린 권 한 줄만 보여 주며 건수를 더하지 않습니다.</li>
<li>나이는 책을 빌린 회원증의 나이입니다. 부모 회원증으로 빌린 책은 들어 있지 않습니다. 정보나루의 6~7세 기록은 이 화면에 없습니다.</li>
<li>AI 답에는 책 번호(ISBN)가 없어 책 이름과 지은이로 맞추고, 헷갈리는 책은 사람이 확인했습니다. 권 번호는 다른 권이 함께 확인될 때만 적었습니다.</li>
<li>AI 추천은 책의 품질이나 판매 순위가 아닙니다. 많이 빌린 책이 꼭 좋은 책이라는 뜻도 아닙니다.</li>
<li>표지는 정보나루가 알려 준 주소에서 불러옵니다. 정보나루는 영리 서비스에 표지 주소를 쓰지 못하게 하며, 이 화면은 광고와 판매가 없는 개인 작품입니다.</li>
</ul></details>
<p>방학 동안 아이에게 권해 줄 책을 찾다가 만들었습니다. 개인 참가작 · <a href="{REPO_URL}" target="_blank" rel="noopener">코드</a></p>
</footer>'''
