"""공유 그림 만들기: 지역·나이·질문 화면마다 메신저에 보이는 그림(1200×630)을 하나씩 만든다.

실행: python3 collect/share_images.py   (build.py 다음에. 끝나면 화면도 다시 만든다)
필요: pip install playwright && playwright install chromium. 만들지 않아도 화면은 공통 그림 share.png로 잘 나온다."""
from __future__ import annotations

import json
import re
from html import escape

import config
import frame
import pages
import shelf
from facts import said_by_ai

SIZE = {"width": 1200, "height": 630}
ROWS = 4
STYLE = """*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;background:#24513c;color:#fff;display:grid;grid-template-columns:1fr 400px;
gap:56px;align-items:center;padding:56px 64px;font-family:"Pretendard Variable",Pretendard,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;word-break:keep-all}
p{margin:0;font-size:26px;color:#cfe3d6}h1{margin:28px 0 36px;font-size:58px;line-height:1.28;letter-spacing:-.02em;text-wrap:balance}em{font-style:normal;color:#f5e6bf}
.card{height:500px;padding:24px 28px;background:#f5e6bf;color:#1d1b17;border-radius:6px}h2{margin:0;padding-bottom:14px;border-bottom:6px double #a8321f;text-align:center;font-size:30px;letter-spacing:.12em}
li{height:96px;display:flex;flex-direction:column;justify-content:center;border-bottom:2px solid #d9c48d;font-size:25px;font-weight:700;white-space:nowrap}
li span{overflow:hidden;text-overflow:ellipsis}li small{font-size:19px;font-weight:400;color:#5d4a1c}ul{margin:0;padding:0;list-style:none}"""


def picture(heading: str, books: list[tuple[str, str]], card: str = "대출 카드") -> str:
    rows = "".join(f"<li><span>{escape(name)}</span><small>{escape(note)}</small></li>" for name, note in books[:ROWS])
    return f"""<!DOCTYPE html><meta charset="utf-8"><link rel="stylesheet" href="{frame.FONT_URL}"><style>{STYLE}</style>
<div><p>AI가 권한 책, 우리 아이들이 빌린 책</p><h1>{heading}</h1><p>출처: GenRank.com, 도서관 정보나루</p></div>
<div class="card"><h2>{card}</h2><ul>{rows}</ul></div>"""


def pictures(data: dict) -> dict[str, str]:
    """화면 주소 → 그림 HTML. 제목은 화면의 h1을 그대로 쓴다."""
    index = json.loads(config.INDEX_FILE.read_text())["books"]
    path, html = shelf.shelf_page(data, index)
    lost = [(b["name"], f'{frame.model_name(b["model"])}: {b["author"]} 작가의 책') for b in shelf.LIST["books"]]
    out = {path: picture(heading(html), lost, "찾지 못한 책")}
    for age in data["ages"]:
        whole = age["regions"]["all"]
        for code, picked in age["regions"].items():
            region = picked if picked["loans"] else whole
            books = [(r["name"], f'{region["name"]} 대출 {r["rank"]}위') for r in region["loans"] if not said_by_ai(r)]
            path, html = pages.place_page(data, age, code, index)
            out[path] = picture(heading(html), books)
        for q in age["questions"]:
            said = [b for b in age["ai_books"] if any(x["question"] == q["slug"] for x in b["by"]) and b["key"] in whole["ai_rank"]]
            books = [(b["name"], f'전국 대출 {whole["ai_rank"][b["key"]]}위') for b in sorted(said, key=lambda b: whole["ai_rank"][b["key"]])]
            path, html = pages.question_page(data, age, q)
            out[path] = picture(heading(html), books)
    return out


def heading(html: str) -> str:
    return re.search(r"<h1>(.*?)</h1>", html, re.S).group(1)


def main() -> None:
    from playwright.sync_api import sync_playwright  # 이 스크립트만 쓰는 도구

    data = pages.load()
    frame.SHARE_DIR.mkdir(exist_ok=True)
    frame.SHARE_MADE.unlink(missing_ok=True)  # 도중에 멈추면 지난 그림을 쓰지 않게
    with sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport=SIZE)
        items = pictures(data)
        for path, html in items.items():
            tab.set_content(html, wait_until="networkidle")
            tab.evaluate("document.fonts.ready")
            tab.screenshot(path=frame.SHARE_DIR / frame.share_name(path))
        browser.close()
    frame.SHARE_MADE.write_text(json.dumps({"built": data["meta"]["built"]}))
    print(f"공유 그림 {len(items)}개를 만들었습니다: {frame.SHARE_DIR}")
    pages.main()


if __name__ == "__main__":
    main()
