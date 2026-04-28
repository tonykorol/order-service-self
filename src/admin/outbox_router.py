from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.admin.deps import verify_admin_secret
from src.outbox.deps import get_outbox_service
from src.outbox.schemas import (
    OutboxDeadEventResponse,
    OutboxDeadEventsResponse,
    OutboxRetryResponse,
)
from src.outbox.service import (
    OutboxEventIsNotDeadError,
    OutboxEventNotFoundError,
    OutboxService,
)

router = APIRouter(
    prefix="/admin/outbox",
    tags=["Admin-outbox"],
    dependencies=[Depends(verify_admin_secret)],
)


@router.get(
    "/dead",
    response_model=OutboxDeadEventsResponse,
)
async def list_dead_events(
    limit: int = Query(default=50, ge=1, le=100),
    service: OutboxService = Depends(get_outbox_service),
) -> OutboxDeadEventsResponse:
    events = await service.get_dead_events(limit=limit)

    return OutboxDeadEventsResponse(
        items=[
            OutboxDeadEventResponse(
                id=event.id,
                event_type=event.event_type,
                payload_json=event.payload_json,
                attempts=event.attempts,
                created_at=event.created_at,
                next_attempt_at=event.next_attempt_at,
            )
            for event in events
        ]
    )


@router.post(
    "/{event_id}/retry",
    response_model=OutboxRetryResponse,
)
async def retry_dead_event(
    event_id: UUID,
    service: OutboxService = Depends(get_outbox_service),
) -> OutboxRetryResponse:
    try:
        event = await service.retry_dead_event(event_id)
    except OutboxEventNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Outbox event not found",
        ) from None
    except OutboxEventIsNotDeadError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only dead outbox events can be retried",
        ) from None

    return OutboxRetryResponse(
        id=event.id,
        status=event.status.value,
    )
