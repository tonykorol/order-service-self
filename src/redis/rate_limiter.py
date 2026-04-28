import logging
import time
from typing import Any

logger = logging.getLogger(__name__)


class RateLimitExceptedError(Exception):
    pass


class RedisSlidingWindowRateLimiter:
    def __init__(
        self,
        redis: Any,
        limit: int,
        window_seconds: int,
    ):
        self.redis = redis
        self.limit = limit
        self.window_seconds = window_seconds

    async def check(self, key: str) -> None:
        logger.info("Checking rate limit: key=%s limit=%s window=%s", key, self.limit, self.window_seconds)

        now = time.time()
        window_start = now - self.window_seconds

        redis_key = f"rate_limit:{key}"

        pipe = self.redis.pipeline(transaction=True)
        await pipe.zremrangebyscore(redis_key, 0, window_start)
        await pipe.zcard(redis_key)
        await pipe.zadd(redis_key, {str(now): now})
        await pipe.expire(redis_key, self.window_seconds)
        results = await pipe.execute()

        current_count = results[1]

        if current_count >= self.limit:
            logger.warning("Rate limit exceeded: key=%s current_count=%s", key, current_count)
            raise RateLimitExceptedError
