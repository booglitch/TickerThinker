import json
import time
from pathlib import Path
from typing import Any, Optional

from app.config import CACHE_DIR


_MEMORY_CACHE: dict[str, tuple[float, Any]] = {}


def _cache_path(key: str) -> Path:
    safe_key = "".join(c if c.isalnum() or c in ("-", "_", ".") else "_" for c in key)
    return CACHE_DIR / f"{safe_key}.json"


def get_cached(key: str, ttl_seconds: int) -> Optional[Any]:
    now = time.time()
    if key in _MEMORY_CACHE:
        ts, value = _MEMORY_CACHE[key]
        if now - ts <= ttl_seconds:
            return value
        del _MEMORY_CACHE[key]

    path = _cache_path(key)
    if path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            ts = float(payload.get("ts", 0))
            if now - ts <= ttl_seconds:
                value = payload.get("data")
                _MEMORY_CACHE[key] = (ts, value)
                return value
        except Exception:
            pass
    return None


def set_cached(key: str, value: Any) -> None:
    now = time.time()
    _MEMORY_CACHE[key] = (now, value)
    path = _cache_path(key)
    try:
        path.write_text(
            json.dumps({"ts": now, "data": value}, ensure_ascii=False),
            encoding="utf-8",
        )
    except Exception:
        pass
