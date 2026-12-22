"""화면에 근거와 함께 보여 줄 발견. 모두 받은 자료에서 센다."""
from __future__ import annotations

from collections import defaultdict

from match import FIXES
from titles import clean_display, normalize


def said_by_ai(row: dict) -> bool:
    """4주 안에 AI 답에 이 책이나 같은 시리즈, 같은 이름의 책이 나왔는지. 하나라도 있으면 '말하지 않음'으로 세지 않는다."""
    return bool(row["ai"] or row["ai_past"] or row["ai_series"] or row["ai_unsure"])


def missed_everywhere(regions: dict, unsaid) -> dict | None:
    """여러 시도의 대출 목록(화면에 보이는 줄)에 들었는데 AI 답에는 한 번도 없던 책 가운데, 가장 많은 시도에 든 책."""
    seen: dict[tuple, list] = defaultdict(list)
    for code, region in regions.items():
        if code == "all":
            continue
        for row in region["loans"]:
            seen[(row["name"], row["author"])].append((region["name"], row))
    clean = {k: v for k, v in seen.items() if all(unsaid(r) for _, r in v)}
    if not clean:
        return None
    (name, author), rows = max(clean.items(), key=lambda kv: (len(kv[1]), -min(r["rank"] for _, r in kv[1])))
    return {"name": name, "author": author, "where": [[place, r["rank"], r["loans"]] for place, r in rows],
            "regions": sum(1 for c, r in regions.items() if c != "all" and r["loans"])}


def answer_entities(results: list[dict]):
    """(주, 모델, 다듬은 이름, 화면용 이름) 하나씩."""
    for q in results:
        for res in q["responses"]:
            for e in res.get("entities", []):
                if e.get("role") == "answer" and normalize(e["name"]):
                    yield q["week_start"], res["model_id"], normalize(e["name"]), clean_display(e["name"].strip("《》"))


def wrong_names(results: list[dict], books: list[dict]) -> list[dict]:
    """AI가 틀리게 부른 책 이름(사람이 확인해 fixes.json에 wrong으로 적은 것)과 바른 이름."""
    out = {}
    for week, model, _, name in answer_entities(results):
        if FIXES.get(name, {}).get("wrong"):
            item = out.setdefault(name, {"said": name, "name": FIXES[name]["as"], "weeks": set(), "models": set()})
            item["weeks"].add(week)
            item["models"].add(model)
    real = {b.get("said"): b for b in books}
    return [{**v, "weeks": len(v["weeks"]), "models": sorted(v["models"]), "url": real.get(k, {}).get("url", ""),
             "author": real.get(k, {}).get("author", "")} for k, v in out.items()]


def one_week_only(results: list[dict]) -> dict:
    """네 주를 모두 잰 AI들만 놓고, 한 주에만 나오고 사라진 책 이름 수."""
    rows = list(answer_entities(results))
    weeks = {w for w, *_ in rows}
    steady = {m for m in {r[1] for r in rows} if {w for w, model, *_ in rows if model == m} == weeks}
    seen = defaultdict(set)
    for week, model, key, _ in rows:
        if model in steady:
            seen[key].add(week)
    return {"names": len(seen), "once": sum(len(w) == 1 for w in seen.values()),
            "always": sum(w == weeks for w in seen.values()), "models": len(steady)}
