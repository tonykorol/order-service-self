from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CreateOrderItemRequest(BaseModel):
    product_id: UUID
    quantity: int = Field(gt=0)


class CreateOrderRequest(BaseModel):
    user_email: EmailStr
    items: list[CreateOrderItemRequest]


class OrderItemResponse(BaseModel):
    product_id: UUID
    quantity: int
    price_snapshot: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderResponse(BaseModel):
    id: UUID
    user_email: EmailStr
    status: str
    items_total: Decimal
    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)
