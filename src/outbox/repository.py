from datetime import datetime
from uuid import UUID

from sqlalchemy import or_, select

from src.common.repository import SQLAlchemyRepository
from src.db.models.enums import OutboxStatus
from src.db.models.outbox import Outbox


class OutboxRepository(SQLAlchemyRepository[Outbox]):
    model = Outbox

    async def get_pending_for_processing(self, limit: int = 10) -> list[Outbox]:
        now = datetime.now()

        stmt = (
            select(Outbox)
            .where(
                Outbox.status == OutboxStatus.pending,
                or_(Outbox.next_attempt_at.is_(None), Outbox.next_attempt_at <= now),
            )
            .order_by(Outbox.created_at.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_dead_events(self, limit: int = 50) -> list[Outbox]:
        stmt = select(Outbox).where(Outbox.status == OutboxStatus.dead).order_by(Outbox.created_at.desc()).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id_for_update(self, event_id: UUID) -> Outbox | None:
        stmt = select(Outbox).where(Outbox.id == event_id).with_for_update()

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
