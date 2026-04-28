from sqlalchemy import select

from src.common.repository import SQLAlchemyRepository
from src.db.models.idempotency import IdempotencyKey


class IdempotencyRepository(SQLAlchemyRepository[IdempotencyKey]):
    model = IdempotencyKey

    async def get_by_key(self, key: str) -> IdempotencyKey | None:
        stmt = select(IdempotencyKey).where(IdempotencyKey.key == key)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
