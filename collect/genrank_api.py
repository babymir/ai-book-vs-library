"""GenRank.com API v2 호출. 이 작품이 쓰는 AI 답 자료는 모두 여기서 받는다.

- GET https://www.genrank.com/api/v2/runs                       측정이 끝난 주 목록
- GET https://www.genrank.com/api/v2/questions/{slug}/results   질문 하나에 대한 AI들의 답 원문과 책 이름
받은 응답은 cache/에 저장해 같은 요청은 다시 부르지 않는다. 키는 환경변수 GENRANK_API_KEY로 넣는다."""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import config
from storage import cache_path, read_key

GENRANK_API = "https://www.genrank.com/api/v2"


def genrank_get(path: str, fresh: bool = False, **params: str) -> dict:
    """GenRank API GET. fresh=True면 저장본을 쓰지 않고 새로 받는다. 실패하면 이유를 알리고 멈춘다."""
    params.setdefault("language", "ko")
    query = urllib.parse.urlencode(sorted(params.items()))
    url = f"{GENRANK_API}{urllib.parse.quote(path)}?{query}"
    cache = cache_path("genrank", url)
    if cache.exists() and not fresh:
        return json.loads(cache.read_text())
    key = read_key(config.GENRANK_KEY_ENV, config.GENRANK_KEY_FILE, "GenRank")
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {key}", "User-Agent": "ai-book-vs-library/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                data = json.load(res)
                left = res.headers.get("X-Quota-Remaining")
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                wait = int(e.headers.get("Retry-After", "20"))
                print(f"GenRank 분당 한도 → {wait}초 기다림", file=sys.stderr)
                time.sleep(wait)
                continue
            raise SystemExit(f"GenRank 호출 실패({e.code}): {path} {e.read()[:200].decode(errors='replace')}")
        except urllib.error.URLError as e:
            raise SystemExit(f"GenRank 연결 실패: {path} ({e.reason})")
    cache.write_text(json.dumps(data, ensure_ascii=False))
    print(f"[GenRank] {path} {params.get('week', '')} 오늘 남은 {left}건", file=sys.stderr)
    time.sleep(2.5)  # 분당 30건 한도
    return data


def finished_runs() -> list[dict]:
    """측정이 끝난 주 목록. 새 주가 나왔는지 보려고 매번 새로 받는다."""
    return genrank_get("/runs", fresh=True)["runs"]


def question_answers(slug: str, week: str) -> dict:
    """질문 하나의 그 주 답: AI별 답 원문(response_text)과 답에 나온 책 이름(entities)."""
    return genrank_get(f"/questions/{slug}/results", week=week)
