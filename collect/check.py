"""화면 자료 점검: data.json을 원본 응답과 한 줄씩 대조한다.
1) 순위·건수·권 번호가 정보나루 원본과 같은지  2) 'AI가 말하지 않음'인 책 이름이 4주 AI 답 원문에 없는지

실행: python3 collect/check.py  (build.py를 돌린 뒤. 틀린 줄이 있으면 1로 끝난다)"""
from __future__ import annotations

import difflib
import json
import re
import sys

import config
import frame
import pages
import shelf
from build import past_weeks, popular_loans, question_results
from facts import said_by_ai
from library_api import library
from next_books import borrowed_together, key_of
from titles import normalize, series_key


def plain(text: str) -> str:
    return re.sub(r"[^가-힣a-z0-9ㄱ-ㅎ]", "", re.sub(r"\(.*?\)|시리즈", "", text).lower().translate(config.SAME_SOUND))


def check_pages(data: dict, wrong: list[str]) -> int:
    """지역·나이 화면의 첫 HTML에 추천 책과 대출 줄이 모두 들어 있는지."""
    count = 0
    for age in data["ages"]:
        for code, region in age["regions"].items():
            rows = (region["loans"] or age["regions"]["all"]["loans"])
            html = (frame.SITE_DIR / frame.place_path(code, age["id"]) / "index.html").read_text()
            shown = re.findall(r'<li><span class="no">(\d+)</span><div><a class="t" href="[^"]+">(.*?)</a><small>.*? · ([\d,]+)건', html)
            want = [(str(r["rank"]), frame.Page.title(r), f'{r["loans"]:,}') for r in rows]
            picks = html.split('<ol class="picks">')[1].split("</ol>")[0].count("<li>")
            none = sum(not said_by_ai(r) for r in rows[:pages.TOP])
            count += len(rows) + 2
            if shown != want:
                wrong.append(f"{region['name']} {age['label']} 화면의 대출 줄이 자료와 다름")
            if picks != min(pages.PICKS, sum(not said_by_ai(r) for r in rows)) or (none and f"{none}종은 AI가" not in html):
                wrong.append(f"{region['name']} {age['label']} 화면의 추천 수나 제목 숫자가 자료와 다름")
    return count


def check_questions(data: dict, wrong: list[str]) -> int:
    """질문 화면의 책 수와 '200권 안' 수가 AI 답 원본·대출 자료와 같은지."""
    count = 0
    for age in data["ages"]:
        for q in age["questions"]:
            html = (frame.SITE_DIR / frame.QUESTIONS[q["slug"]][0] / "index.html").read_text()
            books = [b for b in age["ai_books"] if any(x["question"] == q["slug"] for x in b["by"])]
            hit = sum(b["key"] in age["regions"]["all"]["ai_rank"] for b in books)
            shown = html.split('<ul class="rows">')[1].split("</ul>")[0].count("<li>")
            count += 2
            if shown != len(books) or f"책 {len(books)}종 중" not in html:
                wrong.append(f"질문 화면의 책 수가 자료와 다름: {q['text']}")
            if hit and f"{hit}종이" not in html:
                wrong.append(f"질문 화면의 '200권 안' 수가 자료와 다름: {q['text']}")
    return count


def check_shelf(wrong: list[str]) -> int:
    """'찾을 수 없는 책'의 이름·지은이·인용이 AI 답 원문에 있고, 정보나루에는 같은 이름의 책이 없는지."""
    html = (frame.SITE_DIR / shelf.PATH / "index.html").read_text()
    for b in shelf.LIST["books"]:
        answers = [r.get("response_text") or "" for r in question_results(b["question"], b["week"])["responses"] if r["model_id"] == b["model"]]
        if not any(b["name"] in t and b["author"] in t and b.get("quote", "") in t for t in answers):
            wrong.append(f"찾을 수 없는 책의 이름·지은이·인용이 AI 답 원문과 다름: {b['name']}")
        docs = library("srchBooks", pageNo=1, pageSize=50, title=b["name"])["response"].get("docs", [])
        if any(normalize(d["doc"]["bookname"]) == normalize(b["name"]) for d in docs):
            wrong.append(f"찾을 수 없는 책이 정보나루에 있음: {b['name']}")
        if f"<h3>{b['name']}</h3>" not in html:
            wrong.append(f"찾을 수 없는 책 화면에 빠짐: {b['name']}")
    return 3 * len(shelf.LIST["books"])


def check_next(data: dict, texts: dict[str, list[str]], wrong: list[str]) -> int:
    """다음 책이 정보나루의 함께 빌린 책에 실제로 있고, 그 나이의 AI 답 원문에는 이름이 없는지."""
    count = 0
    for key, found in data["next"].items():
        books = borrowed_together(found["isbn"])
        together, series = [plain(b["bookname"]) for b in books], [key_of(b) for b in books]
        for b in found["books"]:
            count += 2
            name = plain(b["name"])
            if not any(name in t for t in together) and series_key(b["name"], b["author"]) not in series:
                wrong.append(f"다음 책이 함께 빌린 책에 없음: {key} → {b['name']}")
            if len(name) >= 3 and any(name in t for t in texts[found["age"]]):
                wrong.append(f"다음 책 이름이 AI 답에 있음: {key} → {b['name']}")
    return count


def main() -> None:
    data = json.loads(config.OUT_FILE.read_text())
    ages = {a["id"]: a["library_age"] for a in config.AGE_GROUPS}
    checked, wrong, similar = 0, [], set()
    all_texts: dict[str, list[str]] = {}
    for age in data["ages"]:
        weeks = [data["meta"]["week"], *past_weeks(data["meta"]["week"])]
        texts = [plain(r.get("response_text") or "") for q in age["questions"] for w in weeks
                 for r in question_results(q["slug"], w)["responses"]]
        all_texts[age["id"]] = texts
        said = {plain(e["name"]): e["name"] for q in age["questions"] for w in weeks
                for r in question_results(q["slug"], w)["responses"] for e in r.get("entities", [])}
        names = {b["key"]: b["name"] for b in age["ai_books"]}
        for code, region in age["regions"].items():
            docs = popular_loans(ages[age["id"]], "" if code == "all" else code, tuple(data["meta"]["loan_period"]))
            seen = {(int(d["ranking"]), int(d["loan_count"]), d["bookDtlUrl"]) for d in docs}
            for row in region["loans"]:
                checked += 1
                if (row["rank"], row["loans"], row["url"]) not in seen:
                    wrong.append(f"{region['name']} 대출 줄: {row['name']}")
                doc = next((d for d in docs if d["bookDtlUrl"] == row["url"]), {})
                if row["vol"] and row["vol"] != doc.get("vol") and f" {row['vol']}" not in doc.get("bookname", ""):
                    wrong.append(f"{region['name']} 권 번호: {row['name']} {row['vol']}")
                if not said_by_ai(row):
                    checked += 1
                    name = plain(row["name"])
                    if len(name) >= 3 and any(name in t for t in texts):
                        wrong.append(f"{region['name']} AI 답에 이름이 있음: {row['name']}")
                    for near in difflib.get_close_matches(name, said, n=1, cutoff=config.SIMILAR_NAME):
                        similar.add(f"{row['name']} ~ {said[near]}")
            for key, rank in region["ai_rank"].items():
                checked += 1
                titles = [re.sub(r"[()]", "", d["bookname"]) for d in docs if int(d["ranking"]) == rank]
                if not any(plain(names[key]) in plain(t) for t in titles):
                    wrong.append(f"{region['name']} AI 책 순위: {names[key]} {rank}위")
    checked += check_pages(data, wrong) + check_questions(data, wrong) + check_shelf(wrong) + check_next(data, all_texts, wrong)
    print(f"{checked}개 대조, 틀린 것 {len(wrong)}개", *wrong, sep="\n")
    print(f"사람이 볼 비슷한 이름 {len(similar)}개", *sorted(similar), sep="\n")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
