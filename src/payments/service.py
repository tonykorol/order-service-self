import logging
from decimal import Decimal
from uuid import UUID

from src.db.models import Payment
from src.db.models.enums import OrderStatus, PaymentStatus
from src.db.uow import SQLAlchemyUnitOfWork
from src.orders.service import OrderNotFoundError, ProductNotFoundError

logger = logging.getLogger(__name__)


class PaymentNotFound(Exception):
    pass


class InvalidPaymentStatusError(Exception):
    pass


class PaymentsService:
    def __init__(self, uow: SQLAlchemyUnitOfWork):
        self.uow = uow

    async def create_fake_payment_in_current_uow(
        self,
        order_id: UUID,
        amount: Decimal,
    ) -> Payment:
        logger.info("Creating fake payment: order_id=%s amount=%s", order_id, amount)

        order = await self.uow.orders.get_by_id_with_items(order_id)
        if order is None:
            logger.warning("Order not found for fake payment: order_id=%s", order_id)
            raise OrderNotFoundError

        payment = Payment(order_id=order.id, status=PaymentStatus.pending)

        await self.uow.payments.add(payment)

        order.status = OrderStatus.payment_pending

        logger.info(
            "Fake payment created: payment_id=%s order_id=%s",
            payment.id,
            order.id,
        )
        return payment

    async def create_fake_payment(
        self,
        order_id: UUID,
        amount: Decimal,
    ) -> Payment:
        async with self.uow:
            return await self.create_fake_payment_in_current_uow(
                order_id=order_id,
                amount=amount,
            )

    async def handle_callback(
        self,
        payment_id: UUID,
        status: str,
    ) -> None:
        logger.info("Handling payment callback: payment_id=%s status=%s", payment_id, status)
        if status not in {"success", "failed"}:
            logger.warning("Invalid payment callback status: status=%s", status)
            raise InvalidPaymentStatusError

        async with self.uow:
            payment = await self.uow.payments.get_by_id(payment_id)
            if payment is None:
                logger.warning("Payment not found: payment_id=%s", payment_id)
                raise PaymentNotFound

            order = await self.uow.orders.get_by_id_with_items(payment.order_id)
            if order is None:
                raise OrderNotFoundError

            if payment.status in {PaymentStatus.success, PaymentStatus.failed}:
                logger.info(
                    "Payment callback already processed: payment_id=%s status=%s",
                    payment.id,
                    payment.status.value,
                )
                return

            if status == "success":
                payment.status = PaymentStatus.success
                order.status = OrderStatus.paid
                logger.info("Payment succeeded: payment_id=%s order_id=%s", payment.id, order.id)
                return

            payment.status = PaymentStatus.failed
            logger.info("Payment failed, restoring stock: payment_id=%s order_id=%s", payment.id, order.id)

            if order.status != OrderStatus.canceled:
                product_ids = [item.product_id for item in order.items]
                products = await self.uow.orders.get_products_for_update(product_ids)
                products_by_id = {product.id: product for product in products}

                for item in order.items:
                    product = products_by_id.get(item.product_id)
                    if product is None:
                        raise ProductNotFoundError

                    product.stock += item.quantity

                order.status = OrderStatus.canceled

            logger.info("Order canceled after failed payment: order_id=%s", order.id)
