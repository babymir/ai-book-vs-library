"""화면 자료 점검: data.json의 순위·건수가 정보나루 원본 응답과 같은지 한 줄씩 대조한다.

실행: python3 collect/check.py  (build.py를 돌린 뒤. 틀린 줄이 있으면 1로 끝난다)"""
from __future__ import annotations

import json
import re
import sys

import config
from build import popular_loans


def plain(text: str) -> str:
    return re.sub(r"[^가-힣a-z0-9ㄱ-ㅎ]", "", re.sub(r"\(.*?\)|시리즈", "", text).lower())


def main() -> None:
    data = json.loads(config.OUT_FILE.read_text())
    ages = {a["id"]: a["library_age"] for a in config.AGE_GROUPS}
    checked, wrong = 0, []
    for age in data["ages"]:
        names = {b["key"]: b["name"] for b in age["ai_books"]}
        for code, region in age["regions"].items():
            docs = popular_loans(ages[age["id"]], "" if code == "all" else code, tuple(data["meta"]["loan_period"]))
            seen = {(int(d["ranking"]), int(d["loan_count"]), d["bookDtlUrl"]) for d in docs}
            for row in region["loans"]:
                checked += 1
                if (row["rank"], row["loans"], row["url"]) not in seen:
                    wrong.append(f"{region['name']} 대출 줄: {row['name']}")
            for key, rank in region["ai_rank"].items():
                checked += 1
                titles = [re.sub(r"[()]", "", d["bookname"]) for d in docs if int(d["ranking"]) == rank]
                if not any(plain(names[key]) in plain(t) for t in titles):
                    wrong.append(f"{region['name']} AI 책 순위: {names[key]} {rank}위")
    print(f"{checked}개 대조, 틀린 것 {len(wrong)}개", *wrong, sep="\n")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
