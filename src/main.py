from collections.abc import Awaitable
from contextlib import asynccontextmanager
from typing import cast

from fastapi import FastAPI

from src.admin.router import router as admin_router
from src.common.logging import setup_logging
from src.common.request_id import RequestIdMiddleware
from src.health.router import router as health_router
from src.metrics.router import router as metrics_router
from src.orders.router import router as orders_router
from src.payments.router import router as payments_router
from src.products.router import router as products_router
from src.redis.client import redis_client
from src.workers.outbox_worker import OutboxWorker

outbox_worker = OutboxWorker()
setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await cast(Awaitable[bool], redis_client.ping())
    except Exception:
        raise RuntimeError("Redis is not available")
    outbox_worker.start()
    try:
        yield
    finally:
        await outbox_worker.stop()
        await redis_client.aclose()


app = FastAPI(lifespan=lifespan)

app.add_middleware(RequestIdMiddleware)

app.include_router(admin_router)
app.include_router(products_router)
app.include_router(orders_router)
app.include_router(payments_router)
app.include_router(health_router)
app.include_router(metrics_router)
