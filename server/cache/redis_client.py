from __future__ import annotations

import json
import os
import hashlib
from dataclasses import asdict, is_dataclass
from datetime import timedelta
from typing import Any, Optional

import redis


def get_redis() -> redis.Redis:
    redis_url = os.getenv("REDIS_URL")
    if redis_url:
        return redis.from_url(redis_url, decode_responses=True)

    host = os.getenv("REDIS_HOST", "redis")
    port = int(os.getenv("REDIS_PORT", "6379"))
    db = int(os.getenv("REDIS_DB", "0"))
    password = os.getenv("REDIS_PASSWORD")
    return redis.Redis(host=host, port=port, db=db, password=password, decode_responses=True)


def _stable_json(obj: Any) -> str:
    def default(o: Any):
        if is_dataclass(o):
            return asdict(o)
        if hasattr(o, "model_dump"):
            return o.model_dump()
        if hasattr(o, "dict"):
            return o.dict()
        if hasattr(o, "__dict__"):
            return o.__dict__
        return str(o)

    return json.dumps(obj, default=default, sort_keys=True, separators=(",", ":"))


def make_cache_key(prefix: str, payload: dict[str, Any]) -> str:
    raw = _stable_json(payload)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"{prefix}:{digest}"


def cache_get_json(r: redis.Redis, key: str) -> Optional[dict[str, Any]]:
    val = r.get(key)
    if not val:
        return None
    return json.loads(val)


def cache_set_json(
    r: redis.Redis,
    key: str,
    value: dict[str, Any],
    ttl_seconds: int,
) -> None:
    r.set(name=key, value=_stable_json(value), ex=ttl_seconds)


def ttl_from_env(name: str, default_seconds: int) -> int:
    return int(os.getenv(name, str(default_seconds)))


def ping_redis(r: redis.Redis) -> bool:
    try:
        return bool(r.ping())
    except Exception:
        return False