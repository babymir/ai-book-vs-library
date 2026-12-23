"""화면 만들기: site/data/data.json → 지역·나이별 화면, 책별 화면, sitemap.xml.

실행: python3 collect/pages.py   (build.py가 끝나면 자동으로도 돈다)
결과가 첫 HTML에 들어 있어 자바스크립트가 꺼져 있어도, 검색엔진이 읽어도 책 목록이 보인다."""
from __future__ import annotations

import datetime as dt
import json
import shutil
from html import escape
from urllib.parse import quote

import config
from facts import said_by_ai
from titles import normalize

SITE_DIR = config.OUT_FILE.parent.parent
SITE_URL = "https://babymir.github.io/ai-book-vs-library/"
REPO_URL = "https://github.com/babymir/ai-book-vs-library"
FONT_URL = "https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"
HOME = ("all", "school")   # 첫 화면으로 쓸 지역·나이
PICKS, TOP, AI_ROWS = 5, 10, 30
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
        return "GenRank 질문 " + ", ".join(self.ask(q["slug"]) for q in age["questions"] if q["slug"] in slugs)

    def basis(self, age: dict) -> str:
        weeks, (start, end) = self.meta["weeks"], self.meta["loan_period"]
        return (f'AI 답 {age["answers"]}개: {day(weeks[0])}~{day(weeks[-1])} 주 {len(weeks)}번 측정, {self.genrank("GenRank.com")} 질문 {self.questions(age)}. '
                f'대출: {day(start)}~{day(end)}, <a class="src" href="https://www.data4library.kr" target="_blank" rel="noopener">도서관 정보나루</a>.')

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
<link rel="stylesheet" href="{self.root}style.css">
</head>
<body>
<header class="bar"><a class="brand" href="{self.root}">AI가 권한 책, 우리 아이들이 빌린 책</a><a class="card-link" href="#card">대출 카드 <b id="cardCount">0</b></a></header>
<div class="notice" role="status">
<p id="msgLoading" hidden>책을 찾는 중입니다…</p>
<p id="msgSlow" hidden>응답이 늦어지고 있습니다. 조금만 기다려 주세요.</p>
<p id="msgError" hidden>불러오지 못했습니다. 인터넷 연결을 확인하고 <a href="">다시 불러오기</a>를 눌러 주세요. 담아 둔 책은 그대로 있습니다.</p>
<p id="msgOld" hidden>이 자료는 {day(self.meta["built"])}에 만든 것입니다. 새 자료로 바꾸는 일이 늦어지고 있습니다.</p>
</div>
<div class="shell" data-root="{self.root}" data-week="{self.meta["week"]}" data-built="{self.meta["built"]}">
<main id="main">
{main}
</main>
{self.card()}
</div>
{self.foot()}
<script src="{self.root}card.js"></script>
<script src="{self.root}card_image.js"></script>
<script src="{self.root}app.js"></script>
</body>
</html>
'''

    def card(self) -> str:
        return '''<aside class="card" id="card" aria-label="대출 카드">
<button type="button" class="card-bar" id="cardBar" aria-expanded="false" aria-controls="cardBody"><span>대출 카드 <b id="cardBarCount">0</b></span><span class="last" id="cardLast"></span><span class="open" id="cardOpen">펼치기</span></button>
<div class="card-body" id="cardBody">
<h2>대출 카드</h2>
<p class="card-hint" id="cardHint">마음에 드는 책의 ‘담기’를 누르면 여기에 적힙니다. 다 읽으면 도장을 찍어 주세요.</p>
<table><thead><tr><th scope="col">책 이름과 분류 번호</th><th scope="col">읽은 날</th></tr></thead><tbody id="cardRows">''' + '<tr class="empty"><td></td><td></td></tr>' * 4 + '''</tbody></table>
<p class="card-sum" id="cardSum" hidden></p>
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


def ai_line(row: dict, weeks: int) -> str:
    if row["ai"]:
        return f"AI도 이번 주 말함: {models(row['ai'])}"
    if row["ai_past"]:
        return f"이번 주엔 없고 앞선 3주에 말함: {models(row['ai_past'])}"
    if row["ai_series"]:
        return "AI는 같은 시리즈나 자매 책을 말함: " + ", ".join(f"『{n}』" for n in row["ai_series"])
    if row["ai_unsure"]:
        return "AI 답에 같은 이름이 있지만 같은 책인지 확인하지 못함"
    return f"{weeks}주 동안 AI 답에 없음"


# ---------- 지역·나이 화면 ----------
def controls(page: Page, code: str, age_id: str) -> str:
    here = ' aria-current="page"'
    ages = "".join(f'<a href="{page.link(place_path(code, a))}"{here if a == age_id else ""}>{word}</a>'
                   for a, word in AGE_BUTTON.items())
    options = "".join(f'<option value="{page.link(place_path(c, age_id))}"{" selected" if c == code else ""}>'
                      f'{config.REGIONS["" if c == "all" else c]}</option>' for c in PLACE)
    return f'''<div class="controls"><nav class="seg" aria-label="아이 나이">{ages}</nav>
<label>사는 곳 <select id="place">{options}</select></label></div>'''


def fact_missed(page: Page, age: dict) -> tuple[str, str] | None:
    f = age["facts"]["missed"]
    if not f:
        return None
    where = "".join(f"<li><b>{escape(p)}</b> {rank}위 <span>{loans}건</span></li>" for p, rank, loans in sorted(f["where"], key=lambda w: w[1]))
    link = f'<a href="{page.link(book_path(f["name"], f["author"]))}">『{escape(f["name"])}』</a>'
    return f'''{f["regions"]}개 시도 중 {len(f["where"])}곳에서 많이 빌린 {link}, AI 답 {age["answers"]}개에는 한 번도 없었습니다''', f'''<ul class="where">{where}</ul>
<p class="basis">시리즈를 한 종으로 셀 때 대출 상위 30종에 든 시도와 그 지역 정보나루 순위입니다. AI 답과 대출 기간은 위와 같습니다. {page.asked(age)}</p>'''


def fact_wrong(page: Page, data: dict) -> tuple[str, str] | None:
    items = [w for a in data["ages"] for w in a["facts"]["wrong"]]
    if not items:
        return None
    rows = "".join(f'<tr><td><s>{escape(w["said"])}</s><small>{models(w["models"])}, {len(page.meta["weeks"])}주 중 {w["weeks"]}주</small></td>'
                   f'<td><a href="{escape(w["url"])}" target="_blank" rel="noopener">{escape(w["name"])}</a><small>{escape(w["author"])}</small></td></tr>'
                   for w in sorted(items, key=lambda w: -w["weeks"]))
    first = max(items, key=lambda w: w["weeks"])
    return f'''AI는 책 이름을 틀리게 부르기도 합니다. ‘{escape(first["said"])}’의 바른 이름은 『{escape(first["name"])}』입니다''', f'''<table class="names"><thead><tr><th scope="col">AI가 부른 이름</th><th scope="col">도서관에서 찾을 이름</th></tr></thead><tbody>{rows}</tbody></table>
<p class="basis">AI 답 원문의 이름과 정보나루 책 정보를 사람이 하나씩 대조했습니다. {page.genrank()}</p>'''


def fact_once(page: Page, age: dict) -> tuple[str, str]:
    f = age["facts"]["once"]
    share = round(100 * f["once"] / f["names"])
    return f'''AI가 권한 책 이름 {f["names"]}개 중 <span class="keep">{f["once"]}개({share}%)는</span> 한 주만 나오고 사라졌습니다''', f'''<div class="meter" role="img" aria-label="한 주만 {f["once"]}개, 네 주 모두 {f["always"]}개"><i style="width:{share}%"></i></div>
<p>네 주 내내 나온 이름은 {f["always"]}개뿐입니다. 그래서 지난주에 물은 답과 이번 주 답이 크게 다를 수 있습니다.</p>
<p class="basis">네 주를 모두 잰 AI {f["models"]}곳의 답만 셌습니다. {page.genrank("GenRank.com")} 질문 {page.questions(age)}</p>'''


def facts(page: Page, data: dict, age: dict) -> str:
    """첫 번째만 펼쳐 두고 나머지는 제목만 보인다. 누르면 근거가 펼쳐진다."""
    first, *rest = [f for f in (fact_missed(page, age), fact_wrong(page, data), fact_once(page, age)) if f]
    return f'<article class="fact"><h3>{first[0]}</h3>{first[1]}</article>' + "".join(
        f'<details class="fact"><summary><h3>{title}</h3></summary>{body}</details>' for title, body in rest)


def loan_items(page: Page, age: dict, rows: list[dict]) -> str:
    weeks = len(page.meta["weeks"])
    ai_books = {(b["name"], b.get("author")): b for b in age["ai_books"] if b["found"]}
    out = []
    for r in rows:
        none = "" if said_by_ai(r) else ' class="none"'
        more = f' · 같은 시리즈 {r["more"]}권도 200권 안' if r["more"] else ""
        source = page.asked(age, ai_books.get((r["name"], r["author"])))
        out.append(f'<li><span class="no">{r["rank"]}</span><div>{page.title_link(r)}<small>{escape(r["author"])} · {r["loans"]:,}건{more}</small>'
                   f"<small{none}>{escape(ai_line(r, weeks))}</small><small>{source}</small></div>{page.add(r)}</li>")
    return "".join(out)


def ai_items(page: Page, age: dict, region: dict, limit: int = AI_ROWS) -> str:
    rank = region["ai_rank"]
    order = sorted(age["ai_books"], key=lambda b: (rank.get(b["key"], 10**6 if b["found"] else 10**7), -b["weeks"]))
    out = []
    for b in order[:limit]:
        where = f'{region["name"]} 대출 {rank[b["key"]]}위' if b["key"] in rank else (
            f'{region["name"]}에서 많이 빌린 200권 밖' if b["found"] else "도서관 자료에서 어느 책인지 확인하지 못함")
        name = page.title_link(b) if b["found"] else f'<span class="t">{escape(b["name"])}</span>'
        said = f' · AI 답에는 ‘{escape(b["said"])}’' if b.get("said") else ""
        out.append(f'<li><div>{name}<small>{escape(b.get("author") or "")}{said}</small><small>{where} · 4주 중 {b["weeks"]}주 · '
                   f'{models(sorted({x["model"] for x in b["by"]}))}</small><small>{page.asked(age, b)}</small></div>{page.add(b) if b["found"] else ""}</li>')
    return "".join(out)


def question_links(page: Page, data: dict) -> str:
    return "".join(f'<li><a href="{page.link(QUESTIONS[q["slug"]][0])}">{escape(q["text"])}</a><small>{AGE_BUTTON[a["id"]]}</small></li>'
                   for a in data["ages"] for q in a["questions"])


def place_page(data: dict, age: dict, code: str) -> tuple[str, str]:
    page = Page(data, place_path(code, age["id"]))
    picked, whole = age["regions"][code], age["regions"]["all"]
    region = picked if picked["loans"] else whole
    place, who, weeks = region["name"], AGE_WORD[age["id"]], len(page.meta["weeks"])
    rows = region["loans"]
    none = sum(not said_by_ai(r) for r in rows[:TOP])
    unsaid = [r for r in rows if not said_by_ai(r)]
    warn = ""
    if not picked["loans"]:
        warn = f'<p class="warn">정보나루가 이번에 {picked["name"]}의 인기대출 자료를 주지 않았습니다. 빈 화면 대신 전국 기록을 보여 드립니다.</p>'
    elif region["low"]:
        warn = (f'<p class="warn">{place}{josa(place, "은", "는")} 이 나이의 대출 기록이 적어 한두 건에도 순위가 바뀝니다. '
                f'<a href="{page.link(place_path("all", age["id"]))}">전국 목록</a>도 함께 보세요.</p>')
    picks = "".join(f'''<li>{page.cover(r, "cover")}<span class="label">{escape(r["class_no"] or "분류 없음")}</span>
<div class="pick-text">{page.title_link(r)}<small>{escape(r["author"])}</small><small>{place} 대출 {r["rank"]}위 · {r["loans"]:,}건</small><small>AI 답 {age["answers"]}개에 없음</small><small>{page.asked(age)}</small></div>{page.add(r)}</li>'''
                    for r in unsaid[:PICKS])
    fresh = [b for b in age["ai_books"] if b["new"] and b["found"] and not b.get("said") and not b["series"]][:6]
    fresh_items = "".join(f'<li>{page.title_link(b)}<small>{escape(b.get("author") or "")} · {models(sorted({x["model"] for x in b["by"]}))}</small><small>{page.asked(age, b)}</small></li>' for b in fresh)
    next_day = dt.date.fromisoformat(page.meta["week"]) + dt.timedelta(days=8)
    head = f"{place} {who}{josa(who, '이', '가')} 많이 빌린 책 {TOP}종 중"
    result = f"{none}종은 AI가 {weeks}주 내내 말하지 않았습니다" if none else "AI 답에 없던 책은 없습니다"
    main = f'''<section class="hero">
<h1>{head} <em>{result}</em></h1>
<p class="lead">AI 추천에 빠진 우리 동네 인기 책을 골라 도서관에 갑니다.</p>
{controls(page, code, age["id"])}
</section>
{warn}
<p class="since" id="since" data-place="{place_path(code, age["id"]) or "home"}" data-books='{escape(json.dumps([r["name"] for r in unsaid[:PICKS]], ensure_ascii=False))}' hidden></p>
<section aria-labelledby="picksTitle"><h2 id="picksTitle">AI 추천에 빠진 {place} 인기 책</h2>
<ol class="picks">{picks}</ol>
<p class="basis">{page.basis(age)}</p></section>
<section class="facts" aria-labelledby="factsTitle"><h2 id="factsTitle">견줘 보니 드러난 것</h2>
{facts(page, data, age)}</section>
<section class="fresh" aria-labelledby="freshTitle"><h2 id="freshTitle">이번 주 AI 답에 새로 나온 책</h2>
<ul>{fresh_items or "<li>새로 나온 책이 없습니다.</li>"}</ul>
<p class="basis">앞선 3주 답에는 없던 책입니다. {page.genrank("GenRank.com")}이 매주 새로 재므로 다음 자료는 {next_day.month}월 {next_day.day}일 월요일에 올립니다.</p></section>
<section class="ask" aria-labelledby="askTitle"><h2 id="askTitle">AI에게 이렇게 물었습니다</h2>
<ul>{question_links(page, data)}</ul>
<p class="basis">질문을 누르면 AI가 말한 책을 또래가 얼마나 빌렸는지 볼 수 있습니다. 다른 지역은 <a href="#places">지역별 화면</a>에 모아 두었습니다.</p></section>
<section class="all"><details><summary>{place} 또래가 많이 빌린 {len(rows)}종 모두 보기</summary>
<p class="basis">숫자는 정보나루 순위입니다. 건너뛴 순위는 같은 시리즈의 다른 권이거나 어린이 책이 아닌 책입니다. {page.asked(age)}</p>
<ol class="rows">{loan_items(page, age, rows)}</ol></details>
<details><summary>AI가 이번 주 권한 책, {place}에서는 몇 위일까</summary>
<p class="basis">AI 여섯 곳이 이번 주 말한 {len(age["ai_books"])}종 가운데 {place} 또래가 많이 빌린 200권 안에 든 책은 {len(region["ai_rank"])}종입니다. {page.genrank("GenRank.com")} 질문 {page.questions(age)}</p>
<ul class="rows">{ai_items(page, age, region)}</ul></details></section>'''
    title = "AI가 권한 책, 우리 아이들이 빌린 책" if page.path == "" else f"AI 추천에 빠진 {picked['name']} {who} 인기 책"
    names = ", ".join(r["name"] for r in unsaid[:3])
    return page.path, page.html(title, f"{head} {result}. {names} 등을 대출 카드에 담아 도서관에 가세요.", main)


# ---------- 질문 화면 ----------
def question_page(data: dict, age: dict, q: dict) -> tuple[str, str]:
    """한 질문에 AI가 이번 주 말한 책을 전국 또래가 많이 빌린 순서로 놓는다."""
    path = QUESTIONS[q["slug"]][0]
    page, region = Page(data, path), age["regions"]["all"]
    books = [{**b, "by": [x for x in b["by"] if x["question"] == q["slug"]]} for b in age["ai_books"]]
    books = [b for b in books if b["by"]]
    hit = sum(b["key"] in region["ai_rank"] for b in books)
    who = AGE_WORD[age["id"]]
    result = f"{hit}종이 {who}{josa(who, '이', '가')} 많이 빌린 200권 안에 있습니다" if hit else f"{who}{josa(who, '이', '가')} 많이 빌린 200권에 든 책은 없습니다"
    others = "".join(f'<li><a href="{page.link(QUESTIONS[o["slug"]][0])}">{escape(o["text"])}</a><small>{AGE_BUTTON[a["id"]]}</small></li>'
                     for a in data["ages"] for o in a["questions"] if o["slug"] != q["slug"])
    main = f'''<section class="hero"><p class="asked">AI에게 물은 말: “{escape(q["text"])}”</p>
<h1>AI가 말한 책 {len(books)}종 중 <em>{result}</em></h1>
<p class="lead">AI가 권했고 또래도 많이 빌린 책부터 놓았습니다.</p></section>
<section aria-labelledby="listTitle"><h2 id="listTitle">AI가 이 질문에 말한 책</h2>
<p class="basis">{day(q["week"])} 주 측정, <a class="src" href="{config.GENRANK_QUESTION_PAGE.format(slug=q["slug"])}" target="_blank" rel="noopener">GenRank.com에서 이 질문 보기</a>. 놓은 순서는 전국 대출 순위이며 AI가 말한 순서나 책의 품질이 아닙니다. ‘4주 중’은 같은 나이에 물은 두 질문을 합쳐 셌습니다. 대출: {day(page.meta["loan_period"][0])}~{day(page.meta["loan_period"][1])}, 도서관 정보나루.</p>
<ul class="rows">{ai_items(page, {**age, "ai_books": books}, region, len(books))}</ul></section>
<section class="ask" aria-labelledby="askTitle"><h2 id="askTitle">다른 질문</h2><ul>{others}</ul>
<p class="basis"><a href="{page.link(place_path("all", age["id"]))}">AI 추천에 빠진 {who} 인기 책 보기</a></p></section>'''
    return path, page.html(f"“{q['text']}” AI가 말한 책, 또래는 빌렸을까",
                           f"AI가 말한 책 {len(books)}종 중 {result}. 전국 도서관 대출 순위와 함께 봅니다.", main)


# ---------- 책 화면 ----------
def collect_books(data: dict) -> dict[str, dict]:
    books: dict[str, dict] = {}
    for age in data["ages"]:
        for code, region in age["regions"].items():
            for r in region["loans"]:
                b = books.setdefault(book_path(r["name"], r["author"]), {"book": r, "loans": [], "rows": {}, "ai": {}})
                b["loans"].append((code, age["id"], region["name"], r))
                b["rows"].setdefault(age["id"], r)
        for a in age["ai_books"]:
            if a["found"]:
                b = books.setdefault(book_path(a["name"], a["author"]), {"book": a, "loans": [], "rows": {}, "ai": {}})
                b["ai"][age["id"]] = a
    return books


def book_page(data: dict, path: str, item: dict) -> tuple[str, str]:
    page = Page(data, path)
    book, ages = item["book"], {a["id"]: a for a in data["ages"]}
    said = []
    for age_id in AGE_WORD:
        ai, row = item["ai"].get(age_id), item["rows"].get(age_id)
        if ai:
            alias = f' AI는 ‘{escape(ai["said"])}’라고 불렀습니다.' if ai.get("said") else ""
            line = f'이번 주 {models(sorted({x["model"] for x in ai["by"]}))}{josa(models([ai["by"][-1]["model"]]), "이", "가")} 말했고, 4주 중 {ai["weeks"]}주에 나왔습니다.{alias}'
        elif row:
            line = escape(ai_line(row, len(page.meta["weeks"]))) + "."
        else:
            continue
        said.append(f'<li><b>{AGE_BUTTON[age_id]} 책을 물은 답 {ages[age_id]["answers"]}개</b> {line}<small>질문 {page.questions(ages[age_id])}</small></li>')
    loans = "".join(f'<tr><td><a href="{page.link(place_path(c, a))}">{place} {AGE_BUTTON[a]}</a></td><td>{r["rank"]}위</td><td>{r["loans"]:,}건</td>'
                    f'<td>{r["vol"] + "권" if r["vol"] else ""}</td></tr>' for c, a, place, r in item["loans"])
    table = (f'<table class="names"><thead><tr><th scope="col">지역과 나이</th><th scope="col">순위</th><th scope="col">대출</th><th scope="col">가장 많이 빌린 권</th></tr></thead><tbody>{loans}</tbody></table>'
             if loans else "<p>이번 달 어느 지역에서도 대출 상위 30종에 들지 않았습니다.</p>")
    name = escape(book["name"])
    main = f'''<article class="book"><div class="book-top">{page.cover(book, "cover")}
<div><h1>{name}</h1><p>{escape(book.get("author") or "지은이 정보 없음")}{" · 분류 " + escape(book["class_no"]) if book.get("class_no") else ""}</p>
<p class="book-actions">{page.add(book)}{f'<a class="button" href="{escape(book["url"])}" target="_blank" rel="noopener">있는 도서관 찾기</a>' if book.get("url") else ""}</p></div></div>
<h2>AI는 이 책을 말했을까</h2><ul class="said">{"".join(said)}</ul>
<p class="basis">{day(page.meta["weeks"][0])}~{day(page.meta["weeks"][-1])} 주 {len(page.meta["weeks"])}번 측정, {page.genrank()}</p>
<h2>또래는 얼마나 빌렸을까</h2>{table}
<p class="basis">{day(page.meta["loan_period"][0])}~{day(page.meta["loan_period"][1])} 공공도서관 대출, 도서관 정보나루 순위</p>
<p><a href="{page.root}">우리 동네 인기 책 보기</a></p></article>'''
    return path, page.html(f"『{book['name']}』 AI는 말했을까, 또래는 빌렸을까",
                           f"{book['name']}({book.get('author') or ''})을 AI가 추천했는지, 지역별 또래가 도서관에서 얼마나 빌렸는지 보여 줍니다.", main)


def load() -> dict:
    data = json.loads(config.OUT_FILE.read_text())
    data["meta"]["genrank_books_name"] = ", ".join(Page.questions(a) for a in data["ages"])
    return data


def main() -> None:
    data = load()
    pages = [place_page(data, age, code) for age in data["ages"] for code in age["regions"]]
    pages += [question_page(data, age, q) for age in data["ages"] for q in age["questions"]]
    pages += [book_page(data, path, item) for path, item in collect_books(data).items()]
    for folder in ["book", "question", *PLACE.values()]:  # 지난 자료로 만든 화면은 이 스크립트가 만든 폴더만 지운다
        shutil.rmtree(SITE_DIR / folder, ignore_errors=True)
    for path, text in pages:
        (SITE_DIR / path).mkdir(parents=True, exist_ok=True)
        (SITE_DIR / path / "index.html").write_text(text)
    urls = "".join(f"<url><loc>{SITE_URL}{quote(p)}</loc><lastmod>{data['meta']['built']}</lastmod></url>" for p, _ in pages)
    (SITE_DIR / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    (SITE_DIR / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")
    print(f"화면 {len(pages)}개를 만들었습니다: {SITE_DIR}")


if __name__ == "__main__":
    main()
