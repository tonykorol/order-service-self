import asyncio
import logging
import uuid

from src.common.request_id import request_id_ctx
from src.db.session import async_session_maker
from src.db.uow import SQLAlchemyUnitOfWork
from src.metrics.service import increment_worker_errors
from src.outbox.service import OutboxService

logger = logging.getLogger(__name__)


class OutboxWorker:
    def __init__(self, interval_seconds: int = 2):
        self.interval_seconds = interval_seconds
        self._task: asyncio.Task | None = None
        self._stopped = asyncio.Event()

    def start(self) -> None:
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        self._stopped.set()
        if self._task is not None:
            await self._task

    async def _run(self) -> None:
        logger.info("Outbox worker started")

        while not self._stopped.is_set():
            request_id_ctx.set(f"worker-{uuid.uuid4()}")
            try:
                uow = SQLAlchemyUnitOfWork(async_session_maker)
                service = OutboxService(uow)

                await service.process_pending_events()
            except Exception:
                increment_worker_errors()
                logger.exception("Outbox worker iteration failed")

            await asyncio.sleep(self.interval_seconds)

        logger.info("Outbox worker stopped")
