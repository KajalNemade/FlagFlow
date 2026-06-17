import json
from typing import Any
import redis.asyncio as aioredis
from .config import settings

_redis: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
    return _redis


async def close_redis() -> None:
    global _redis
    if _redis:
        await _redis.aclose()
        _redis = None


# ── Key builders ─────────────────────────────────────────────────────────────
def flag_state_key(workspace_slug: str, env_slug: str, flag_key: str) -> str:
    return f"flag:state:{workspace_slug}:{env_slug}:{flag_key}"


def flag_version_key(workspace_slug: str, env_slug: str) -> str:
    return f"flag:version:{workspace_slug}:{env_slug}"


def sdk_key_cache(key_hash: str) -> str:
    return f"sdk:key:{key_hash}"


def rate_limit_key(identifier: str, window: str) -> str:
    return f"rate:{identifier}:{window}"


def analytics_buffer_key(env_id: str) -> str:
    return f"analytics:buffer:{env_id}"


# ── Cache helpers ─────────────────────────────────────────────────────────────
async def cache_set(key: str, value: Any, ttl: int = 60) -> None:
    r = await get_redis()
    await r.setex(key, ttl, json.dumps(value))


async def cache_get(key: str) -> Any | None:
    r = await get_redis()
    raw = await r.get(key)
    return json.loads(raw) if raw else None


async def cache_delete(key: str) -> None:
    r = await get_redis()
    await r.delete(key)


async def cache_increment(key: str) -> int:
    r = await get_redis()
    return await r.incr(key)


async def publish_flag_update(workspace_slug: str, env_slug: str, payload: dict) -> None:
    r = await get_redis()
    channel = f"ff:updates:{workspace_slug}:{env_slug}"
    await r.publish(channel, json.dumps(payload))
