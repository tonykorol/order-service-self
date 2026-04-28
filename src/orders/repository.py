from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.common.repository import SQLAlchemyRepository
from src.db.models import Order, OrderItem, Product


class OrderRepository(SQLAlchemyRepository[Order]):
    model = Order

    async def get_by_id_with_items(self, order_id: UUID) -> Order | None:
        stmt = select(Order).where(Order.id == order_id).options(selectinload(Order.items))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_products_for_update(
        self,
        product_ids: Sequence[UUID],
    ) -> list[Product]:
        stmt = select(Product).where(Product.id.in_(product_ids)).with_for_update()

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def add_item(self, item: OrderItem) -> OrderItem:
        self.session.add(item)
        await self.session.flush()
        return item

    async def add_items(self, items: list[OrderItem]) -> list[OrderItem]:
        self.session.add_all(items)
        await self.session.flush()
        return items
