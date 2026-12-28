"""화면용 자료 만들기: GenRank AI 추천 책 + 도서관 정보나루 인기대출 → site/data/data.json

실행: python3 collect/build.py                       (최신 완료 주, 어제까지 30일)
      python3 collect/build.py 2026-12-20 2026-12-21 (측정 주, 대출 기간의 마지막 날 지정)
받은 응답은 cache/에 저장되므로 다시 돌려도 같은 호출을 반복하지 않는다."""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from collections import Counter, defaultdict

import config
import pages
from genrank_api import finished_runs, question_answers
from library_api import library
from children import ChildrenBooks
from facts import missed_everywhere, one_week_only, said_by_ai, wrong_names
from next_books import next_books
from match import FIXES, loan_rank, loans_of, resolve
from titles import clean_display, normalize, series_key, series_name, short_author, sister_key
from volumes import Volumes, name_without_number

CITATION_TYPES = {
    "shopping": "온라인 서점·쇼핑", "portal": "포털(블로그·카페)", "social": "SNS·영상",
    "public": "공공기관", "community": "커뮤니티", "media": "언론", "official": "출판사·공식", "other": "기타 누리집",
}


def latest_week() -> str:
    runs = finished_runs()
    done = [r["week_start"] for r in runs if r.get("status") == "completed"]
    if not done:
        raise SystemExit("GenRank에 완료된 측정 주가 없습니다.")
    return max(done)


def past_weeks(week: str) -> list[str]:
    """이번 주 앞의 측정 주들(모두 합쳐 AI_WEEKS주)."""
    last = dt.date.fromisoformat(week)
    return [(last - dt.timedelta(weeks=n)).isoformat() for n in range(1, config.AI_WEEKS)]


def question_results(slug: str, week: str) -> dict:
    data = question_answers(slug, week)
    if not data.get("responses"):
        raise SystemExit(f"GenRank 질문 결과가 비었습니다: {slug} {week}")
    return data


def collect_ai_books(questions: list[dict]) -> tuple[dict, dict]:
    """질문들의 AI 답에서 책 모으기. 반환: (책 key → 정보, 모델 → 인용 종류 수)."""
    books: dict[str, dict] = {}
    sources: dict[str, Counter] = defaultdict(Counter)
    for q in questions:
        for res in q["responses"]:
            model = res["model_id"]
            for c in res.get("citations", []):
                sources[model][c.get("type", "other")] += 1
            for e in res.get("entities", []):
                if e.get("role") != "answer":
                    continue
                name = clean_display(e["name"].strip("《》"))
                name = FIXES.get(name, {}).get("same", name)
                key = normalize(name)
                if not key or "skip" in FIXES.get(name, {}):
                    continue
                book = books.setdefault(key, {"key": key, "name": name, "by": []})
                book["by"].append({
                    "model": model, "question": q["question"]["slug"], "rank": e.get("rank"), "week": q["week_start"],
                })
    return books, {m: dict(c) for m, c in sources.items()}


def loan_period(end: dt.date) -> tuple[str, str]:
    start = end - dt.timedelta(days=config.LOAN_DAYS - 1)
    return start.isoformat(), end.isoformat()


def popular_loans(age: str, region: str, period: tuple[str, str]) -> list[dict]:
    """정보나루 인기대출 200권(원본 그대로)."""
    params = dict(startDt=period[0], endDt=period[1], age=age, pageNo=1, pageSize=config.LOAN_FETCH)
    if region:
        params["region"] = region
    return [d["doc"] for d in library("loanItemSrch", **params)["response"].get("docs", [])]


def letters(text: str) -> str:
    return re.sub(r"[^0-9a-z가-힣ㄱ-ㅎ]", "", text.lower().translate(config.SAME_SOUND))


def ai_marks(doc: dict, now: list[dict], past: list[dict], answers: list[str]) -> dict:
    """도서관 책 한 권을 AI가 말했는지: 이번 주(ai) / 앞선 3주(ai_past) / 같은 시리즈의 다른 책(ai_series) / 이름만 같음(ai_unsure)."""
    def models(books: list[dict]) -> list[str]:
        return sorted({b["model"] for bk in books for b in bk["by"]})

    found_now, found_past = ([b for b in books if b["found"]] for books in (now, past))
    same_now = [b for b in found_now if loan_rank(b, [doc])]
    same_past = [b for b in found_past if loan_rank(b, [doc])]
    sibling = [] if same_now or same_past else [b for b in now + past
                                                      if b.get("group") == sister_key(doc["bookname"], doc.get("authors", ""))]
    title = letters(normalize(doc["bookname"]))
    in_text = len(title) >= 3 and any(title in a for a in answers)
    return {"ai": models(same_now), "ai_past": [m for m in models(same_past) if m not in models(same_now)],
            "ai_series": sorted({b["name"] for b in sibling}),
            "ai_unsure": bool(in_text and not (same_now or same_past or sibling))}


def loan_rows(docs: list[dict], is_children: ChildrenBooks, volume: Volumes, marks) -> list[dict]:
    """화면용 줄: 어린이 책만, 같은 시리즈는 가장 많이 빌린 권 한 줄로. 순위·건수는 그 권의 것(합치지 않음)."""
    rows: dict[str, dict] = {}
    for d in filter(is_children, docs):
        key = series_key(d["bookname"], d.get("authors", ""))
        if key in rows:
            rows[key]["more"] += 1
        else:
            rows[key] = {"more": 0, "_doc": d}
    shown = []
    for key, row in list(rows.items())[: config.LOAN_SHOW]:
        d = row["_doc"]
        shown.append({"rank": int(d["ranking"]), "name": name_without_number(d), "vol": volume(d),
                      "author": short_author(d.get("authors", "")), "loans": loans_of(d),
                      "class_no": d.get("class_no", ""), "url": d.get("bookDtlUrl", ""), "image": d.get("bookImageURL", ""),
                      "series": series_name(key), "more": row["more"]} | marks(d))
    return shown


def region_view(docs: list[dict], books: list[dict], rows: list[dict]) -> dict:
    ranks = {b["key"]: loan_rank(b, docs) for b in books}
    last = rows[-1]["loans"] if rows else 0
    return {"loans": rows, "ai_rank": {k: r for k, r in ranks.items() if r},
            "last_loans": last, "low": 0 < last <= config.LOW_LOANS, "total": len(docs)}


def write_review(rows: list[tuple], unknown: list[tuple]) -> None:
    """사람이 볼 확인표. 책 맞추기는 '지은이 미확인'·'없음'을 보고 fixes.json을, 어린이책은 기호가 비어 뺀 책을 보고 children_checked.json을 고친다."""
    lines = ["나이\tISBN\t책\t지은이\t출판사\t순위"] + ["\t".join(map(str, r)) for r in unknown]
    (config.CACHE_DIR / "어린이책_확인표.tsv").write_text("\n".join(lines))
    lines = ["나이\t언제\tAI가 말한 이름\t이은 책\t지은이\t결과"] + ["\t".join(map(str, r)) for r in rows]
    path = config.CACHE_DIR / "확인표.tsv"
    path.write_text("\n".join(lines))
    print(f"책 맞추기 확인표: {path}", file=sys.stderr)


def main() -> None:
    week = sys.argv[1] if len(sys.argv) > 1 else latest_week()
    last_day = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date.today() - dt.timedelta(days=1)
    period = loan_period(last_day)
    print(f"측정 주 {week}, 대출 기간 {period[0]}~{period[1]}", file=sys.stderr)
    result = {"meta": {"week": week, "loan_period": period, "built": dt.date.today().isoformat(),
                       "weeks": sorted([week, *past_weeks(week)]),
                       "loan_days": config.LOAN_DAYS, "loan_fetch": config.LOAN_FETCH,
                       "citation_types": CITATION_TYPES, "genrank_url": config.GENRANK_PAGE},
              "models": [], "ages": []}
    following: dict[str, dict] = {}
    review, unknown = [], []
    for age in config.AGE_GROUPS:
        qs = [question_results(s, week) for s in age["questions"]]
        if not result["models"]:
            result["models"] = [{"id": m["model_id"], "name": m["name"], "provider": m["provider"]}
                                for m in qs[0]["models"]]
            result["meta"]["methodology"] = qs[0].get("methodology_version")
        old = [question_results(s, w) for s in age["questions"] for w in past_weeks(week)]
        found, sources = collect_ai_books(qs)
        found_past, _ = collect_ai_books(old)
        books, past = list(found.values()), list(found_past.values())
        loans = {code: popular_loans(age["library_age"], code, period) for code in config.REGIONS}
        pool = [d for docs in loans.values() for d in docs]
        texts = [[r["response_text"] for q in group for r in q["responses"] if r.get("response_text")] for group in (qs, old)]
        for when, group, answers, search in (("이번 주", books, texts[0], True), ("앞선 3주", past, texts[1], False)):
            for b in group:
                said = b["name"]
                wrong = FIXES.get(said, {}).get("wrong", False)  # 틀린 이름 표에 바른 책 링크가 필요해 지난 주 것도 찾는다
                status = resolve(b, answers, pool, search or wrong)
                review.append((age["label"], when, said, b.get("library_title", ""), b.get("authors", ""), status))
        for b in books:  # 어느 AI든 이 책을 말한 주의 수
            same = [b, found_past.get(b["key"], {"by": []})]
            b["new"] = not found_past.get(b["key"])  # 앞선 3주 답에는 없던 책
            b["weeks"] = len({x["week"] for bk in same for x in bk["by"]})
        is_children, volume = ChildrenBooks(pool), Volumes(pool)
        plain_answers = [letters(t) for group in texts for t in group]

        def marks(doc: dict) -> dict:
            return ai_marks(doc, books, past, plain_answers)

        rows = {code: loan_rows(docs, is_children, volume, marks) for code, docs in loans.items()}
        regions = {code or "all": {"name": name} | region_view(loans[code], books, rows[code])
                   for code, name in config.REGIONS.items()}
        facts = {"missed": missed_everywhere(regions, lambda r: not said_by_ai(r)),
                 "wrong": wrong_names(qs + old, books + past), "once": one_week_only(qs + old)}
        following = next_books(str(age["id"]), regions, pool, is_children, volume, marks) | following
        for b in books:
            for k in ("authors", "group", "library_title"):
                b.pop(k, None)
        unknown += [(age["label"], isbn, *v) for isbn, v in is_children.unknown.items()]
        result["ages"].append({
            "id": age["id"], "label": age["label"],
            "questions": [{"slug": q["question"]["slug"], "text": q["question"]["text"],
                           "week": q["week_start"]} for q in qs],
            "ai_books": sorted(books, key=lambda b: -len({x["model"] for x in b["by"]})),
            "sources": sources, "answers": sum(map(len, texts)), "facts": facts, "regions": regions,
        })
        print(f"{age['label']}: AI 책 {len(books)}권(도서관에서 찾음 {sum(b['found'] for b in books)}권), "
              f"전국 많이 빌린 {config.LOAN_FETCH}권 안 {len(regions['all']['ai_rank'])}권", file=sys.stderr)
    result["next"] = following
    write_review(review, unknown)
    config.OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.OUT_FILE.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    config.NEXT_FILE.write_text(json.dumps(result["next"], ensure_ascii=False, separators=(",", ":")))
    import paste_index  # 이 파일의 함수를 쓰므로 여기서 부른다
    paste_index.main()
    pages.main()
    print(f"저장: {config.OUT_FILE} ({config.OUT_FILE.stat().st_size // 1024}KB)", file=sys.stderr)


if __name__ == "__main__":
    main()
