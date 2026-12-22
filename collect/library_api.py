"""도서관 정보나루 Open API 호출. 받은 응답은 cache/에 저장해 같은 요청은 다시 부르지 않는다."""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import config
from storage import cache_path, read_key


def library(func: str, **params: str) -> dict:
    """도서관 정보나루 API GET. 키는 캐시 이름·오류 메시지에 넣지 않는다."""
    params["format"] = "json"
    query = urllib.parse.urlencode(sorted(params.items()))
    cache = cache_path(f"library_{func}", query)
    if cache.exists():
        return json.loads(cache.read_text())
    key = read_key(config.LIBRARY_KEY_ENV, config.LIBRARY_KEY_FILE, "도서관 정보나루")
    url = f"{config.LIBRARY_BASE}/{func}?authKey={urllib.parse.quote(key)}&{query}"
    data = None
    for attempt in range(3):  # 정보나루는 가끔 빈 응답을 준다 → 잠깐 쉬고 다시
        try:
            with urllib.request.urlopen(url, timeout=60) as res:
                data = json.load(res)
            break
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
            if attempt == 2:
                raise SystemExit(f"정보나루 응답 실패(3번 시도): {func} {query} ({type(e).__name__})")
            time.sleep(3)
    error = data.get("response", {}).get("error")
    if error:
        raise SystemExit(f"정보나루 오류: {func} {query} → {error}")
    cache.write_text(json.dumps(data, ensure_ascii=False))
    print(f"[정보나루] {func} {query}", file=sys.stderr)
    time.sleep(0.4)
    return data
