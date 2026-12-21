"""화면용 자료 만들기: GenRank AI 추천 책 + 도서관 정보나루 인기대출 → site/data/data.json

실행: python3 collect/build.py            (최신 완료 주)
      python3 collect/build.py 2026-12-20 (주 지정)
받은 응답은 cache/에 저장되므로 다시 돌려도 같은 호출을 반복하지 않는다."""
from __future__ import annotations

import datetime as dt
import json
import sys
from collections import Counter, defaultdict

import config
from clients import genrank, library
from match import FIXES, loan_doc, loan_rank, loans_of, resolve, year_of
from titles import clean_display, is_children_book, normalize, series_key, series_name, short_author

CITATION_TYPES = {
    "shopping": "온라인 서점·쇼핑", "portal": "포털(블로그·카페)", "social": "SNS·영상",
    "public": "공공기관", "community": "커뮤니티", "media": "언론", "official": "출판사·공식", "other": "기타 누리집",
}


def latest_week() -> str:
    runs = genrank("/runs", fresh=True)["runs"]
    done = [r["week_start"] for r in runs if r.get("status") == "completed"]
    if not done:
        raise SystemExit("GenRank에 완료된 측정 주가 없습니다.")
    return max(done)


def question_results(slug: str, week: str) -> dict:
    data = genrank(f"/questions/{slug}/results", week=week)
    if not data.get("responses"):
        raise SystemExit(f"GenRank 질문 결과가 비었습니다: {slug} {week}")
    return data


def collect_ai_books(questions: list[dict]) -> tuple[dict, dict]:
    """질문들의 AI 답에서 책 모으기. 반환: (책 key → 정보, 모델 → 인용 종류 수)."""
    books: dict[str, dict] = {}
    sources: dict[str, Counter] = defaultdict(Counter)
    for q in questions:
        cells = {(c["entity_id"], c["model_id"]): c for c in q["cells_4w"]["cells"]}
        for res in q["responses"]:
            model = res["model_id"]
            for c in res.get("citations", []):
                sources[model][c.get("type", "other")] += 1
            for e in res.get("entities", []):
                if e.get("role") != "answer":
                    continue
                key = normalize(e["name"])
                if not key or "skip" in FIXES.get(clean_display(e["name"].strip("《》")), {}):
                    continue
                book = books.setdefault(key, {"key": key, "name": clean_display(e["name"].strip("《》")), "by": []})
                cell = cells.get((e["id"], model), {})
                book["by"].append({
                    "model": model, "question": q["question"]["slug"], "rank": e.get("rank"),
                    "mentions4w": cell.get("mentions"), "trials4w": cell.get("trials"),
                })
    return books, {m: dict(c) for m, c in sources.items()}


def loan_period(today: dt.date) -> tuple[str, str]:
    end = today - dt.timedelta(days=1)
    start = end - dt.timedelta(days=config.LOAN_DAYS - 1)
    return start.isoformat(), end.isoformat()


def popular_loans(age: str, region: str, period: tuple[str, str]) -> list[dict]:
    """정보나루 인기대출 200권(원본 그대로)."""
    params = dict(startDt=period[0], endDt=period[1], age=age, pageNo=1, pageSize=config.LOAN_FETCH)
    if region:
        params["region"] = region
    return [d["doc"] for d in library("loanItemSrch", **params)["response"].get("docs", [])]


def loan_rows(docs: list[dict], books: list[dict]) -> list[dict]:
    """화면용 줄: 어린이 책만, 같은 시리즈는 가장 많이 빌린 권 한 줄로. 순위·건수는 그 권의 것(합치지 않음)."""
    rows: dict[str, dict] = {}
    for d in filter(is_children_book, docs):
        key = series_key(d["bookname"], d.get("authors", ""))
        if key in rows:
            rows[key]["more"] += 1
            continue
        # 제목이 같아도 지은이가 다르면 다른 책이므로 AI 쪽 책과는 순위 찾기와 같은 방법으로 잇는다
        rows[key] = {"rank": int(d["ranking"]), "name": clean_display(d["bookname"]), "vol": d.get("vol", ""),
                     "author": short_author(d.get("authors", "")), "loans": loans_of(d), "year": year_of(d),
                     "class_no": d.get("class_no", ""), "url": d.get("bookDtlUrl", ""), "image": d.get("bookImageURL", ""),
                     "series": series_name(key), "more": 0, "key": key, "_doc": d}
    shown = list(rows.values())[: config.LOAN_SHOW]
    for row in shown:
        doc = row.pop("_doc")
        row["ai"] = sorted({b["model"] for bk in books if bk["found"]
                            and (bk["group"] == row["key"] or loan_rank(bk, [doc])) for b in bk["by"]})
        row.pop("key")
    return shown


def region_view(docs: list[dict], books: list[dict]) -> dict:
    ranks = {b["key"]: loan_rank(b, docs) for b in books}
    at50 = loans_of(docs[49]) if len(docs) >= 50 else 0
    return {"loans": loan_rows(docs, books), "ai_rank": {k: r for k, r in ranks.items() if r},
            "loans_at_50": at50, "low": 0 < at50 <= config.LOW_LOANS_AT_50, "total": len(docs)}


def write_review(rows: list[tuple]) -> None:
    """사람이 볼 확인표. '지은이 미확인'·'없음'을 보고 fixes.json을 고친다."""
    lines = ["나이\tAI가 말한 이름\t이은 책\t지은이\t해\t결과"] + ["\t".join(map(str, r)) for r in rows]
    path = config.CACHE_DIR / "확인표.tsv"
    path.write_text("\n".join(lines))
    print(f"책 맞추기 확인표: {path}", file=sys.stderr)


def main() -> None:
    week = sys.argv[1] if len(sys.argv) > 1 else latest_week()
    period = loan_period(dt.date.today())
    print(f"측정 주 {week}, 대출 기간 {period[0]}~{period[1]}", file=sys.stderr)
    result = {"meta": {"week": week, "loan_period": period, "built": dt.date.today().isoformat(),
                       "loan_days": config.LOAN_DAYS, "loan_fetch": config.LOAN_FETCH,
                       "citation_types": CITATION_TYPES, "genrank_url": config.GENRANK_PAGE},
              "models": [], "ages": []}
    review = []
    for age in config.AGE_GROUPS:
        qs = [question_results(s, week) for s in age["questions"]]
        if not result["models"]:
            result["models"] = [{"id": m["model_id"], "name": m["name"], "provider": m["provider"]}
                                for m in qs[0]["models"]]
            result["meta"]["methodology"] = qs[0].get("methodology_version")
        found, sources = collect_ai_books(qs)
        books = list(found.values())
        loans = {code: popular_loans(age["library_age"], code, period) for code in config.REGIONS}
        pool = [d for docs in loans.values() for d in docs]
        answers = [r.get("response_text") or "" for q in qs for r in q["responses"]]
        for b in books:
            said = b["name"]
            status = resolve(b, answers, pool)
            now = loan_doc(b, loans[""])  # 이번에 많이 빌린 권이 있으면 그 권의 해 → 왼쪽·오른쪽 목록이 같은 기준
            if now and year_of(now):
                b["year"] = year_of(now)
            review.append((age["label"], said, b.get("library_title", ""), b.get("authors", ""), b.get("year", ""), status))
        regions = {code or "all": {"name": name} | region_view(loans[code], books)
                   for code, name in config.REGIONS.items()}
        for b in books:
            for k in ("authors", "group", "library_title"):
                b.pop(k, None)
        result["ages"].append({
            "id": age["id"], "label": age["label"],
            "questions": [{"slug": q["question"]["slug"], "text": q["question"]["text"],
                           "week": q["week_start"]} for q in qs],
            "ai_books": sorted(books, key=lambda b: -len({x["model"] for x in b["by"]})),
            "sources": sources, "regions": regions,
        })
        print(f"{age['label']}: AI 책 {len(books)}권(도서관에서 찾음 {sum(b['found'] for b in books)}권), "
              f"전국 많이 빌린 {config.LOAN_FETCH}권 안 {len(regions['all']['ai_rank'])}권", file=sys.stderr)
    write_review(review)
    config.OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.OUT_FILE.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    print(f"저장: {config.OUT_FILE} ({config.OUT_FILE.stat().st_size // 1024}KB)", file=sys.stderr)


if __name__ == "__main__":
    main()
