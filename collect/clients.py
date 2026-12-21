"""GenRank·정보나루 API 호출. 받은 응답은 cache/에 저장해 같은 요청은 다시 부르지 않는다."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import config


def _read_key(env: str, file: Path, name: str) -> str:
    key = os.environ.get(env, "").strip()
    if not key and file.exists():
        key = file.read_text().strip()
    if not key:
        raise SystemExit(f"{name} API 키가 없습니다. 환경변수 {env}에 넣어 주세요.")
    return key


def _cache_path(prefix: str, text: str) -> Path:
    config.CACHE_DIR.mkdir(exist_ok=True)
    return config.CACHE_DIR / f"{prefix}_{hashlib.sha1(text.encode()).hexdigest()[:16]}.json"


def genrank(path: str, fresh: bool = False, **params: str) -> dict:
    """GenRank API GET. fresh=True면 저장본을 쓰지 않고 새로 받는다. 실패하면 이유를 알리고 멈춘다."""
    params.setdefault("language", "ko")
    query = urllib.parse.urlencode(sorted(params.items()))
    url = f"{config.GENRANK_BASE}{urllib.parse.quote(path)}?{query}"
    cache = _cache_path("genrank", url)
    if cache.exists() and not fresh:
        return json.loads(cache.read_text())
    key = _read_key(config.GENRANK_KEY_ENV, config.GENRANK_KEY_FILE, "GenRank")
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


def library(func: str, **params: str) -> dict:
    """도서관 정보나루 API GET. 키는 캐시 이름·오류 메시지에 넣지 않는다."""
    params["format"] = "json"
    query = urllib.parse.urlencode(sorted(params.items()))
    cache = _cache_path(f"library_{func}", query)
    if cache.exists():
        return json.loads(cache.read_text())
    key = _read_key(config.LIBRARY_KEY_ENV, config.LIBRARY_KEY_FILE, "도서관 정보나루")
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
