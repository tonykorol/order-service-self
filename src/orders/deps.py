from fastapi import Depends

from src.db.deps import get_uow
from src.db.uow import SQLAlchemyUnitOfWork
from src.orders.service import OrderService
from src.redis.client import redis_client
from src.redis.rate_limiter import RedisSlidingWindowRateLimiter


def get_order_service(
    uow: SQLAlchemyUnitOfWork = Depends(get_uow),
) -> OrderService:
    return OrderService(uow)


def get_order_rate_limiter() -> RedisSlidingWindowRateLimiter:
    return RedisSlidingWindowRateLimiter(redis=redis_client, limit=5, window_seconds=60)
