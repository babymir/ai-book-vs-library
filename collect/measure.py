"""화면 실측: 폭별로 옆으로 넘치는지, 글자와 바탕의 명암비, 글자 크기, 누르는 곳의 크기를 잰다.

실행: python3 collect/measure.py [주소]   (주소가 없으면 공개된 화면을 잰다)
필요: pip install playwright && playwright install chromium"""
from __future__ import annotations

import sys

import frame

WIDTHS = (320, 360, 390, 768, 1280)
PATHS = {"첫 화면": "", "부산 0~5세": "busan/baby/", "찾지 못한 책": "not-found/", "질문 화면": "question/must-read/"}
MEASURE = """() => {
  const rgb = (c) => (c.match(/[\\d.]+/g) || []).map(Number);
  const lum = (c) => { const [r, g, b] = c.map((v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
  const seen = (e) => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && getComputedStyle(e).visibility !== 'hidden'; };
  const green = [36, 81, 60];
  const back = (e) => { for (let n = e; n; n = n.parentElement) { if (n.matches('.hero')) return green; const c = rgb(getComputedStyle(n).backgroundColor); if (c.length === 3 || c[3] === 1) return c.slice(0, 3); } return [255, 255, 255]; };
  let contrast = 99, font = 99, where = '';
  for (const e of document.querySelectorAll('body *')) {
    if (!seen(e) || ![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    const s = getComputedStyle(e), a = lum(rgb(s.color).slice(0, 3)), b = lum(back(e)), ratio = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    if (ratio < contrast) { contrast = ratio; where = e.textContent.trim().slice(0, 20); }
    font = Math.min(font, parseFloat(s.fontSize));
  }
  const small = [...document.querySelectorAll('button, select, textarea, summary, .button, .seg a, .spines a')].filter(seen)
    .filter((e) => { const r = e.getBoundingClientRect(); return r.height < 44 || r.width < 40; }).map((e) => e.textContent.trim().slice(0, 12));
  return { over: document.documentElement.scrollWidth - innerWidth, contrast: Math.round(contrast * 10) / 10, where, font, small: [...new Set(small)] };
}"""


def main() -> None:
    from playwright.sync_api import sync_playwright  # 화면을 재는 데만 쓰는 도구

    base = sys.argv[1] if len(sys.argv) > 1 else frame.SITE_URL
    print("| 화면 | 폭 | 옆으로 넘침 | 가장 낮은 명암비 | 가장 작은 글자 | 작은 단추 |\n|---|---|---|---|---|---|")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, path in PATHS.items():
            tab = browser.new_page()
            for width in WIDTHS:
                tab.set_viewport_size({"width": width, "height": 844})
                tab.goto(base + path)
                m = tab.evaluate(MEASURE)
                print(f"| {name} | {width}px | {m['over']}px | {m['contrast']}:1 ({m['where']}) | {m['font']:g}px | {', '.join(m['small']) or '없음'} |")
        browser.close()


if __name__ == "__main__":
    main()
