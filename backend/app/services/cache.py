"""Small cache layer: Redis when configured, in-process TTL dict otherwise."""
from __future__ import annotations

import json
import time
from typing import Any

from app.core.config import settings

try:  # pragma: no cover - optional dependency at runtime
    import redis.asyncio as aioredis
except Exception:  # pragma: no cover
    aioredis = None

_memory: dict[str, tuple[float, str]] = {}
_client = None
_redis_failed = False


def _redis():
    global _client, _redis_failed
    if _client is None and settings.redis_url and not _redis_failed and aioredis is not None:
        try:
            _client = aioredis.from_url(settings.redis_url, encoding="utf-8", decode_responses=True)
        except Exception:
            _redis_failed = True
    return _client


async def cache_get(key: str) -> Any | None:
    client = _redis()
    if client is not None:
        try:
            raw = await client.get(key)
            if raw:
                return json.loads(raw)
        except Exception:
            pass
    hit = _memory.get(key)
    if not hit:
        return None
    expires, raw = hit
    if expires < time.time():
        _memory.pop(key, None)
        return None
    return json.loads(raw)


async def cache_set(key: str, value: Any, ttl: int = 60) -> None:
    raw = json.dumps(value, default=str)
    client = _redis()
    if client is not None:
        try:
            await client.set(key, raw, ex=ttl)
            return
        except Exception:
            pass
    _memory[key] = (time.time() + ttl, raw)


async def cache_delete_prefix(prefix: str) -> None:
    client = _redis()
    if client is not None:
        try:
            async for key in client.scan_iter(f"{prefix}*"):
                await client.delete(key)
        except Exception:
            pass
    for key in [k for k in _memory if k.startswith(prefix)]:
        _memory.pop(key, None)
