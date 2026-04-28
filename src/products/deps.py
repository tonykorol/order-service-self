from fastapi import Depends

from src.db.deps import get_uow
from src.db.uow import SQLAlchemyUnitOfWork
from src.products.service import ProductService


def get_product_service(
    uow: SQLAlchemyUnitOfWork = Depends(get_uow),
) -> ProductService:
    return ProductService(uow)
