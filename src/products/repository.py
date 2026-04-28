import base64
import json
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, or_, select

from src.common.repository import SQLAlchemyRepository
from src.db.models import Product
from src.products.dto import ProductFiltersDTO, UpdateProductDTO


class ProductRepository(SQLAlchemyRepository[Product]):
    model = Product

    async def get_by_name(self, name: str) -> Product | None:
        stmt = select(Product).where(func.lower(Product.name) == name.lower())
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, product: Product, dto: UpdateProductDTO) -> Product:
        if dto.price is not None:
            product.price = dto.price
        if dto.stock is not None:
            product.stock = dto.stock
        if dto.is_active is not None:
            product.is_active = dto.is_active

        await self.session.flush()
        return product

    async def list(self, filters: ProductFiltersDTO) -> tuple[list[Product], str | None]:
        limit = min(filters.limit, 100)

        stmt = select(Product)

        if filters.q:
            q = f"%{filters.q.strip().lower()}%"
            stmt = stmt.where(func.lower(Product.name).like(q))

        if filters.is_active is not None:
            stmt = stmt.where(Product.is_active == filters.is_active)

        cursor_data = self._decode_cursor(filters.cursor)
        if cursor_data:
            stmt = stmt.where(
                or_(
                    Product.created_at < cursor_data["created_at"],
                    (Product.created_at == cursor_data["created_at"]) & (Product.id < cursor_data["id"]),
                )
            )

        stmt = stmt.order_by(Product.created_at.desc(), Product.id.desc()).limit(limit + 1)

        result = await self.session.execute(stmt)
        products = list(result.scalars().all())

        items = products[:limit]
        has_next = len(products) > limit

        next_cursor = None
        if has_next and items:
            last = items[-1]
            next_cursor = self._encode_cursor(
                {
                    "created_at": last.created_at.isoformat(),
                    "id": str(last.id),
                }
            )

        return items, next_cursor

    @staticmethod
    def _encode_cursor(data: dict[str, Any]) -> str:
        raw = json.dumps(data, separators=(",", ":")).encode()
        return base64.urlsafe_b64encode(raw).decode()

    @staticmethod
    def _decode_cursor(cursor: str | None) -> dict[str, Any] | None:
        if not cursor:
            return None

        raw = base64.urlsafe_b64decode(cursor.encode())
        data = json.loads(raw.decode())

        return {
            "created_at": datetime.fromisoformat(data["created_at"]),
            "id": UUID(data["id"]),
        }
