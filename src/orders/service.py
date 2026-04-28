import hashlib
import json
import logging
from decimal import Decimal
from uuid import UUID

from src.db.models import IdempotencyKey, Order, OrderItem, Outbox
from src.db.models.enums import OrderStatus
from src.db.uow import SQLAlchemyUnitOfWork
from src.orders.dto import CreateOrderDTO, OrderDTO
from src.orders.mappers import order_to_dto
from src.products.service import ProductNotFoundError

logger = logging.getLogger(__name__)


class IdempotencyKeyConflictError(Exception):
    pass


class ProductInactiveError(Exception):
    pass


class InsufficientStockError(Exception):
    pass


class EmptyOrderError(Exception):
    pass


class OrderNotFoundError(Exception):
    pass


class PaidOrderCanNotBeCanceledError(Exception):
    pass


class OrderService:
    def __init__(self, uow: SQLAlchemyUnitOfWork):
        self.uow = uow

    async def create_order(
        self,
        dto: CreateOrderDTO,
        idempotency_key: str,
    ) -> OrderDTO:
        logger.info(
            "Creating order: user_email=%s items_count=%s idempotency_key=%s",
            dto.user_email,
            len(dto.items),
            idempotency_key,
        )
        if not dto.items:
            raise EmptyOrderError

        request_hash = self._build_request_hash(dto)

        async with self.uow:
            existing_key = await self.uow.idempotency.get_by_key(idempotency_key)

            if existing_key is not None:
                logger.info(
                    "Idempotency key found: key=%s order_id=%s",
                    idempotency_key,
                    existing_key.order_id,
                )
                if existing_key.request_hash != request_hash:
                    logger.warning("Idempotency key conflict: key=%s", idempotency_key)
                    raise IdempotencyKeyConflictError

                if existing_key.order_id is None:
                    raise IdempotencyKeyConflictError

                existing_order = await self.uow.orders.get_by_id_with_items(existing_key.order_id)

                if existing_order is None:
                    raise IdempotencyKeyConflictError

                return order_to_dto(existing_order)

            product_ids = [item.product_id for item in dto.items]
            products = await self.uow.orders.get_products_for_update(product_ids)

            products_by_id = {product.id: product for product in products}

            if len(products_by_id) != len(set(product_ids)):
                logger.warning("Some products not found: product_ids=%s", product_ids)
                raise ProductNotFoundError

            total = Decimal("0.00")
            order_items: list[OrderItem] = []

            order = Order(user_email=dto.user_email, status=OrderStatus.reserved, items_total=Decimal("0.00"))

            await self.uow.orders.add(order)

            for item in dto.items:
                product = products_by_id[item.product_id]

                if not product.is_active:
                    logger.warning("Inactive product in order: product_id=%s", product.id)
                    raise ProductInactiveError

                if product.stock < item.quantity:
                    logger.warning(
                        "Insufficient stock: product_id=%s stock=%s requested=%s",
                        product.id,
                        product.stock,
                        item.quantity,
                    )
                    raise InsufficientStockError

                product.stock -= item.quantity

                item_total = product.price * item.quantity
                total += item_total

                order_items.append(
                    OrderItem(
                        order_id=order.id,
                        product_id=product.id,
                        quantity=item.quantity,
                        price_snapshot=product.price,
                    )
                )

            order.items_total = total

            await self.uow.orders.add_items(order_items)

            outbox_event = Outbox(
                event_type="order.created",
                payload_json={
                    "order_id": str(order.id),
                    "total": str(total),
                    "items": [
                        {
                            "product_id": str(item.product_id),
                            "quantity": item.quantity,
                            "price_snapshot": str(item.price_snapshot),
                        }
                        for item in order_items
                    ],
                },
            )
            await self.uow.outbox.add(outbox_event)

            idempotency = IdempotencyKey(key=idempotency_key, request_hash=request_hash, order_id=order.id)
            await self.uow.idempotency.add(idempotency)

            order_with_items = await self.uow.orders.get_by_id_with_items(order.id)
            if order_with_items is None:
                raise RuntimeError("Created order was not found")

            logger.info(
                "Order created: order_id=%s user_email=%s total=%s",
                order.id,
                order.user_email,
                order.items_total,
            )
            return order_to_dto(order_with_items)

    @staticmethod
    def _build_request_hash(dto: CreateOrderDTO) -> str:
        payload = {
            "user_email": dto.user_email,
            "items": [
                {
                    "product_id": str(item.product_id),
                    "quantity": item.quantity,
                }
                for item in dto.items
            ],
        }

        raw = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    async def get_order(self, order_id: UUID) -> OrderDTO | None:
        async with self.uow:
            order = await self.uow.orders.get_by_id_with_items(order_id)
            if order is None:
                return None

            return order_to_dto(order)

    async def cancel_order(self, order_id: UUID) -> OrderDTO:
        logger.info("Canceling order: order_id=%s", order_id)

        async with self.uow:
            order = await self.uow.orders.get_by_id_with_items(order_id)
            if order is None:
                logger.warning("Order not found for cancel: order_id=%s", order_id)
                raise OrderNotFoundError

            if order.status == OrderStatus.paid:
                logger.warning("Paid order cancel rejected: order_id=%s", order_id)
                raise PaidOrderCanNotBeCanceledError

            if order.status == OrderStatus.canceled:
                logger.info("Order already canceled: order_id=%s", order_id)
                return order_to_dto(order)

            product_ids = [item.product_id for item in order.items]
            products = await self.uow.orders.get_products_for_update(product_ids)
            products_by_id = {product.id: product for product in products}

            for item in order.items:
                product = products_by_id.get(item.product_id)
                if product is None:
                    raise ProductNotFoundError

                product.stock += item.quantity

            order.status = OrderStatus.canceled

            logger.info("Order canceled and stock restored: order_id=%s", order.id)
            return order_to_dto(order)
