from collections.abc import Awaitable
from typing import cast

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.deps import get_session
from src.redis.client import redis_client

router = APIRouter(tags=["Health"])


@router.get(path="/healthz")
async def healthz(session: AsyncSession = Depends(get_session)) -> dict:
    checks = {
        "api": "ok",
        "postgres": "unknown",
        "redis": "unknown",
    }

    await session.execute(text("SELECT 1"))
    checks["postgres"] = "ok"

    await cast(Awaitable[bool], redis_client.ping())
    checks["redis"] = "ok"

    return {
        "status": "ok",
        "checks": checks,
    }
