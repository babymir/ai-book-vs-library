"""화면용 자료 만들기: GenRank AI 추천 책 + 도서관 정보나루 인기대출 → site/data/data.json

실행: python3 collect/build.py            (최신 완료 주)
      python3 collect/build.py 2026-12-20 (주 지정)
받은 응답은 cache/에 저장되므로 다시 돌려도 같은 호출을 반복하지 않는다."""
from __future__ import annotations

import datetime as dt
import json
import statistics
import sys
from collections import Counter, defaultdict

import config
from clients import genrank, library
from titles import canonical_keys, clean_display, is_children_book, normalize, same_book, search_title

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
                if not key:
                    continue
                book = books.setdefault(key, {"key": key, "name": clean_display(e["name"].strip("《》")), "by": []})
                cell = cells.get((e["id"], model), {})
                book["by"].append({
                    "model": model, "question": q["question"]["slug"], "rank": e.get("rank"),
                    "mentions4w": cell.get("mentions"), "trials4w": cell.get("trials"),
                })
    return books, {m: dict(c) for m, c in sources.items()}


def library_info(book: dict) -> None:
    """정보나루 제목 검색으로 처음 나온 해·누적 대출·대표 판본 붙이기."""
    docs = library("srchBooks", title=search_title(book["name"]), pageNo=1, pageSize=50)["response"].get("docs", [])
    hits = [d["doc"] for d in docs if same_book(book["key"], normalize(d["doc"]["bookname"]))]
    exact = [h for h in hits if normalize(h["bookname"]) == book["key"]]
    if "시리즈" not in book["name"]:  # 한 권짜리는 같은 제목만(스핀오프 제외), 시리즈는 여러 권 모두
        hits = exact or hits
    if not hits:
        book["found"] = False
        return
    years = [int(h["publication_year"]) for h in hits if str(h.get("publication_year", "")).isdigit()]
    top = max(hits, key=lambda h: int(h.get("loan_count") or 0))
    book.update(found=True, first_year=min(years) if years else None,
                total_loans=sum(int(h.get("loan_count") or 0) for h in hits),
                author=top.get("authors", ""), isbn=top.get("isbn13", ""), url=top.get("bookDtlUrl", ""),
                image=top.get("bookImageURL", ""))


def loan_period(today: dt.date) -> tuple[str, str]:
    end = today - dt.timedelta(days=1)
    start = end - dt.timedelta(days=config.LOAN_DAYS - 1)
    return start.isoformat(), end.isoformat()


def popular_loans(age: str, region: str, period: tuple[str, str]) -> list[dict]:
    """인기대출을 받아 아동 책만 남기고 같은 시리즈를 한 줄로 묶는다."""
    params = dict(startDt=period[0], endDt=period[1], age=age, pageNo=1, pageSize=config.LOAN_FETCH)
    if region:
        params["region"] = region
    docs = [d["doc"] for d in library("loanItemSrch", **params)["response"].get("docs", [])]
    docs = [d for d in docs if is_children_book(d["bookname"])]
    canon = canonical_keys([normalize(d["bookname"]) for d in docs])
    groups: list[dict] = []
    for d in docs:
        key = canon[normalize(d["bookname"])]
        g = next((x for x in groups if x["key"] == key), None)
        loans = int(d.get("loan_count") or 0)
        year = int(d["publication_year"]) if str(d.get("publication_year", "")).isdigit() else None
        if g:
            g["loans"] += loans
            g["volumes"] += 1
            g["names"].append(d["bookname"].split(":")[0])
            if year and (g["year"] is None or year < g["year"]):
                g["year"] = year
        else:
            groups.append({"key": key, "name": clean_display(d["bookname"]), "loans": loans, "volumes": 1,
                           "year": year, "isbn": d.get("isbn13", ""), "url": d.get("bookDtlUrl", ""), "image": d.get("bookImageURL", ""),
                           "names": [d["bookname"].split(":")[0]]})
    for g in groups:  # 시리즈는 가장 짧은 권 이름으로
        if g["volumes"] > 1:
            g["name"] = clean_display(min(g["names"], key=len))
    groups.sort(key=lambda g: -g["loans"])
    for i, g in enumerate(groups, 1):
        g["rank"] = i
    return groups


def region_view(groups: list[dict], books: dict) -> dict:
    ai_rank = {}
    for key in books:
        g = next((g for g in groups if same_book(key, g["key"])), None)
        if g:
            ai_rank[key] = g["rank"]
    shown = []
    for g in groups[: config.LOAN_SHOW]:
        models = sorted({b["model"] for k, v in books.items() if same_book(k, g["key"]) for b in v["by"]})
        shown.append({k: g[k] for k in ("rank", "name", "loans", "volumes", "year", "url", "image")} | {"ai": models})
    top1 = groups[0]["loans"] if groups else 0
    return {"loans": shown, "ai_rank": ai_rank, "top1_loans": top1,
            "small_sample": top1 < config.SMALL_SAMPLE, "groups": len(groups)}


def model_summary(models: list[dict], books: dict, national: dict) -> list[dict]:
    out = []
    for m in models:
        mine = [b for b in books.values() if any(x["model"] == m["model_id"] for x in b["by"])]
        years = [b["first_year"] for b in mine if b.get("first_year")]
        in_top = [b["key"] for b in mine if national["ai_rank"].get(b["key"], 10**6) <= config.TOP_N]
        out.append({"model": m["model_id"], "books": len(mine), "in_top_national": len(in_top),
                    "median_year": int(statistics.median(years)) if years else None,
                    "years_known": len(years)})
    return out


def main() -> None:
    week = sys.argv[1] if len(sys.argv) > 1 else latest_week()
    period = loan_period(dt.date.today())
    print(f"측정 주 {week}, 대출 기간 {period[0]}~{period[1]}", file=sys.stderr)
    result = {"meta": {"week": week, "loan_period": period, "built": dt.date.today().isoformat(),
                       "top_n": config.TOP_N, "loan_days": config.LOAN_DAYS,
                       "citation_types": CITATION_TYPES, "genrank_url": config.GENRANK_PAGE},
              "models": [], "ages": []}
    for age in config.AGE_GROUPS:
        qs = [question_results(s, week) for s in age["questions"]]
        if not result["models"]:
            result["models"] = [{"id": m["model_id"], "name": m["name"], "provider": m["provider"]}
                                for m in qs[0]["models"]]
            result["meta"]["methodology"] = qs[0].get("methodology_version")
        books, sources = collect_ai_books(qs)
        for b in books.values():
            library_info(b)
        regions = {}
        for code, name in config.REGIONS.items():
            regions[code or "all"] = {"name": name} | region_view(popular_loans(age["library_age"], code, period), books)
        result["ages"].append({
            "id": age["id"], "label": age["label"],
            "questions": [{"slug": q["question"]["slug"], "text": q["question"]["text"],
                           "week": q["week_start"]} for q in qs],
            "ai_books": sorted(books.values(), key=lambda b: -len({x["model"] for x in b["by"]})),
            "sources": sources,
            "models": model_summary(qs[0]["models"], books, regions["all"]),
            "regions": regions,
        })
        n = regions["all"]
        print(f"{age['label']}: AI 책 {len(books)}권, 전국 대출 {config.TOP_N}위 안 "
              f"{sum(1 for r in n['ai_rank'].values() if r <= config.TOP_N)}권", file=sys.stderr)
    config.OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.OUT_FILE.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    print(f"저장: {config.OUT_FILE} ({config.OUT_FILE.stat().st_size // 1024}KB)", file=sys.stderr)


if __name__ == "__main__":
    main()
