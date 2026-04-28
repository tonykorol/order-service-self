from fastapi import Depends

from src.db.deps import get_uow
from src.db.uow import SQLAlchemyUnitOfWork
from src.payments.service import PaymentsService


def get_payment_service(
    uow: SQLAlchemyUnitOfWork = Depends(get_uow),
) -> PaymentsService:
    return PaymentsService(uow)
