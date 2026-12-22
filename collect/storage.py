"""API 키 읽기와 받은 응답 저장 자리."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

import config


def read_key(env: str, file: Path, name: str) -> str:
    key = os.environ.get(env, "").strip()
    if not key and file.exists():
        key = file.read_text().strip()
    if not key:
        raise SystemExit(f"{name} API 키가 없습니다. 환경변수 {env}에 넣어 주세요.")
    return key


def cache_path(prefix: str, text: str) -> Path:
    config.CACHE_DIR.mkdir(exist_ok=True)
    return config.CACHE_DIR / f"{prefix}_{hashlib.sha1(text.encode()).hexdigest()[:16]}.json"
