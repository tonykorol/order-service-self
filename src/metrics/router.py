from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.deps import get_session
from src.metrics.service import MetricsService, get_worker_errors

router = APIRouter(tags=["Metrics"])


@router.get(path="/metrics")
async def metrics(session: AsyncSession = Depends(get_session)) -> Response:
    service = MetricsService(session)

    total_orders = await service.get_total_orders()
    outbox_pending = await service.get_outbox_pending()
    worker_errors = get_worker_errors()

    content = "\n".join(
        [
            "# HELP orders_total Total created orders",
            "# TYPE orders_total counter",
            f"orders_total {total_orders}",
            "# HELP outbox_pending Pending outbox events",
            "# TYPE outbox_pending gauge",
            f"outbox_pending {outbox_pending}",
            "# HELP worker_errors Worker errors count",
            "# TYPE worker_errors counter",
            f"worker_errors {worker_errors}",
            "",
        ]
    )

    return Response(
        content=content,
        media_type="text/plain; version=0.0.4",
    )
