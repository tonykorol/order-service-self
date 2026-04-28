from types import TracebackType

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.common.uow import AbstractUnitOfWork
from src.idempotency.repository import IdempotencyRepository
from src.orders.repository import OrderRepository
from src.outbox.repository import OutboxRepository
from src.payments.repository import PaymentRepository
from src.products.repository import ProductRepository


class SQLAlchemyUnitOfWork(AbstractUnitOfWork):
    products: ProductRepository
    orders: OrderRepository
    idempotency: IdempotencyRepository
    outbox: OutboxRepository
    payments: PaymentRepository

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]):
        self.session_factory = session_factory
        self.session: AsyncSession | None = None

    async def __aenter__(self) -> "SQLAlchemyUnitOfWork":
        self.session = self.session_factory()

        self.products = ProductRepository(self.session)
        self.orders = OrderRepository(self.session)
        self.idempotency = IdempotencyRepository(self.session)
        self.outbox = OutboxRepository(self.session)
        self.payments = PaymentRepository(self.session)
        return self

    async def __aexit__(
        self, exc_type: type[BaseException] | None, exc_val: BaseException | None, exc_tb: TracebackType | None
    ) -> None:
        if self.session is None:
            return

        try:
            if exc_type:
                await self.rollback()
            else:
                await self.commit()
        finally:
            await self.session.close()

    async def commit(self) -> None:
        if self.session is None:
            raise RuntimeError("UnitOfWork session is not initialized")

        await self.session.commit()

    async def rollback(self) -> None:
        if self.session is None:
            raise RuntimeError("UnitOfWork session is not initialized")

        await self.session.rollback()
