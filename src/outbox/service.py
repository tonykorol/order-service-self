import logging
from datetime import datetime, timedelta
from uuid import UUID

from src.db.models import Outbox
from src.db.models.enums import OutboxStatus
from src.db.uow import SQLAlchemyUnitOfWork
from src.payments.service import PaymentsService

logger = logging.getLogger(__name__)


class OutboxEventNotFoundError(Exception):
    pass


class OutboxEventIsNotDeadError(Exception):
    pass


class OutboxService:
    def __init__(
        self,
        uow: SQLAlchemyUnitOfWork,
        max_attempts: int = 5,
    ):
        self.uow = uow
        self.max_attempts = max_attempts

    async def process_pending_events(self) -> None:
        logger.info("Processing pending outbox events")
        async with self.uow:
            events = await self.uow.outbox.get_pending_for_processing(limit=10)
            logger.info("Fetched outbox events: count=%s", len(events))

            for event in events:
                logger.info(
                    "Processing outbox event: event_id=%s event_type=%s attempts=%s",
                    event.id,
                    event.event_type,
                    event.attempts,
                )
                try:
                    await self._process_event(event)
                    event.status = OutboxStatus.sent
                    logger.info("Outbox event sent: event_id=%s", event.id)
                except Exception:
                    logger.exception(
                        "Outbox event processing failed: event_id=%s attempts=%s",
                        event.id,
                        event.attempts,
                    )
                    event.attempts += 1

                    if event.attempts >= self.max_attempts:
                        event.status = OutboxStatus.dead
                        logger.error("Outbox event moved to dead: event_id=%s", event.id)
                        continue

                    event.next_attempt_at = self._calculate_next_attempt_at(attempts=event.attempts)
                    logger.info(
                        "Outbox event scheduled for retry: event_id=%s next_attempt_at=%s attempts=%s",
                        event.id,
                        event.next_attempt_at,
                        event.attempts,
                    )

    async def _process_event(self, event: Outbox) -> None:
        if event.event_type == "order.created":
            await self._process_order_created(event)
            return

        raise ValueError(f"Unsupported outbox event type: {event.event_type}")

    async def _process_order_created(self, event: Outbox) -> None:
        payload = event.payload_json

        payment_service = PaymentsService(self.uow)

        await payment_service.create_fake_payment_in_current_uow(order_id=payload["order_id"], amount=payload["total"])

    @staticmethod
    def _calculate_next_attempt_at(attempts: int) -> datetime:
        delay_seconds = min(2**attempts, 60)

        return datetime.now() + timedelta(seconds=delay_seconds)

    async def get_dead_events(self, limit: int = 50) -> list[Outbox]:
        async with self.uow:
            return await self.uow.outbox.get_dead_events(limit=limit)

    async def retry_dead_event(self, event_id: UUID) -> Outbox:
        async with self.uow:
            event = await self.uow.outbox.get_by_id_for_update(event_id)

            if event is None:
                raise OutboxEventNotFoundError

            if event.status != OutboxStatus.dead:
                raise OutboxEventIsNotDeadError

            logger.info("Returning dead outbox event to pending: event_id=%s", event_id)
            event.status = OutboxStatus.pending
            event.next_attempt_at = None
            event.attempts = 0

            return event
