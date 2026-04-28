from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.common.repository import SQLAlchemyRepository
from src.db.models import Payment


class PaymentRepository(SQLAlchemyRepository[Payment]):
    model = Payment

    async def get_by_id_with_order(self, payment_id: UUID) -> Payment | None:
        stmt = select(Payment).where(Payment.id == payment_id).options(selectinload(Payment.order))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
