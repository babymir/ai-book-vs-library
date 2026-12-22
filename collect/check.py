"""화면 자료 점검: data.json을 원본 응답과 한 줄씩 대조한다.
1) 순위·건수·권 번호가 정보나루 원본과 같은지  2) 'AI가 말하지 않음'인 책 이름이 4주 AI 답 원문에 없는지

실행: python3 collect/check.py  (build.py를 돌린 뒤. 틀린 줄이 있으면 1로 끝난다)"""
from __future__ import annotations

import difflib
import json
import re
import sys

import config
from build import past_weeks, popular_loans, question_results, said_by_ai


def plain(text: str) -> str:
    return re.sub(r"[^가-힣a-z0-9ㄱ-ㅎ]", "", re.sub(r"\(.*?\)|시리즈", "", text).lower().translate(config.SAME_SOUND))


def main() -> None:
    data = json.loads(config.OUT_FILE.read_text())
    ages = {a["id"]: a["library_age"] for a in config.AGE_GROUPS}
    checked, wrong, similar = 0, [], set()
    for age in data["ages"]:
        weeks = [data["meta"]["week"], *past_weeks(data["meta"]["week"])]
        texts = [plain(r.get("response_text") or "") for q in age["questions"] for w in weeks
                 for r in question_results(q["slug"], w)["responses"]]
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
    print(f"{checked}개 대조, 틀린 것 {len(wrong)}개", *wrong, sep="\n")
    print(f"사람이 볼 비슷한 이름 {len(similar)}개", *sorted(similar), sep="\n")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
