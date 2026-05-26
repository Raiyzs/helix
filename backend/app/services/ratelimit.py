import time
import redis.asyncio as aioredis
from app.config import settings

_redis: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.redis_url, decode_responses=True)
    return _redis


async def check_rate_limit(key_id: str, rpm_limit: int) -> tuple[bool, int]:
    """Sliding window rate limit. Returns (allowed, retry_after_seconds)."""
    r = await get_redis()
    now = time.time()
    window = 60  # 1 minute
    redis_key = f"rl:rpm:{key_id}"

    pipe = r.pipeline()
    pipe.zremrangebyscore(redis_key, 0, now - window)
    pipe.zcard(redis_key)
    pipe.zadd(redis_key, {str(now): now})
    pipe.expire(redis_key, window * 2)
    results = await pipe.execute()

    current_count = results[1]
    if current_count >= rpm_limit:
        oldest = await r.zrange(redis_key, 0, 0, withscores=True)
        retry_after = max(1, int(window - (now - oldest[0][1]))) if oldest else window
        return False, retry_after
    return True, 0


async def increment_token_usage(key_id: str, tokens: int) -> int:
    r = await get_redis()
    key = f"rl:tpd:{key_id}:{int(time.time() // 86400)}"
    total = await r.incrby(key, tokens)
    await r.expire(key, 86400 * 2)
    return total


async def get_token_usage_today(key_id: str) -> int:
    r = await get_redis()
    key = f"rl:tpd:{key_id}:{int(time.time() // 86400)}"
    val = await r.get(key)
    return int(val) if val else 0
