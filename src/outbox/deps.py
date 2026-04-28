from fastapi import Depends

from src.db.deps import get_uow
from src.db.uow import SQLAlchemyUnitOfWork
from src.outbox.service import OutboxService


def get_outbox_service(
    uow: SQLAlchemyUnitOfWork = Depends(get_uow),
) -> OutboxService:
    return OutboxService(uow)
