"""붙여 넣기 시험 자료: 저장해 둔 AI 답 원문과 GenRank가 뽑은 이름을 cache/에 모은다(저장소에는 올리지 않음).

실행: python3 collect/paste_test_data.py && node collect/paste_test.js"""
from __future__ import annotations

import json

import config
from build import popular_loans, question_results
from paste_index import INDEX_FILE
from titles import author_names, normalize


def main() -> None:
    data = json.loads(config.OUT_FILE.read_text())
    period = tuple(data["meta"]["loan_period"])
    people = {normalize(n) for a in config.AGE_GROUPS for code in config.REGIONS
              for d in popular_loans(a["library_age"], code, period) for n in author_names(d.get("authors", ""))}
    answers = []
    for age in data["ages"]:
        for q in age["questions"]:
            for week in data["meta"]["weeks"]:
                for r in question_results(q["slug"], week)["responses"]:
                    if not r.get("response_text"):
                        continue
                    names = [(normalize(e["name"]), e.get("role")) for e in r.get("entities", [])]
                    answers.append({"age": age["id"], "model": r["model_id"], "text": r["response_text"],
                                    "answer": [n for n, role in names if n and role == "answer" and n not in people],
                                    "all": [n for n, _ in names if n]})
    (config.CACHE_DIR / "paste_test.json").write_text(json.dumps(answers, ensure_ascii=False))
    books = json.loads(INDEX_FILE.read_text())["books"]
    (config.CACHE_DIR / "norm_test.json").write_text(json.dumps({b["n"]: normalize(b["n"]) for b in books}, ensure_ascii=False))
    print(f"AI 답 {len(answers)}개를 모았습니다(작가 이름 {len(people)}개는 정답에서 뺌)")


if __name__ == "__main__":
    main()
