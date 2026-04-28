from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import Order, Outbox
from src.db.models.enums import OutboxStatus

worker_errors_counter = 0


def increment_worker_errors() -> None:
    global worker_errors_counter
    worker_errors_counter += 1


def get_worker_errors() -> int:
    return worker_errors_counter


class MetricsService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_total_orders(self) -> int:
        stmt = select(func.count(Order.id))
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def get_outbox_pending(self) -> int:
        stmt = select(func.count(Outbox.id)).where(Outbox.status == OutboxStatus.pending)
        result = await self.session.execute(stmt)
        return result.scalar_one()
