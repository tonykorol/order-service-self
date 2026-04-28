from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class OutboxDeadEventResponse(BaseModel):
    id: UUID
    event_type: str
    payload_json: dict[str, Any]
    attempts: int
    created_at: datetime
    next_attempt_at: datetime | None


class OutboxDeadEventsResponse(BaseModel):
    items: list[OutboxDeadEventResponse]


class OutboxRetryResponse(BaseModel):
    id: UUID
    status: str
