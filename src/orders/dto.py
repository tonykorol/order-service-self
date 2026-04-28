from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class CreateOrderItemDTO(BaseModel):
    product_id: UUID
    quantity: int


class CreateOrderDTO(BaseModel):
    user_email: str
    items: list[CreateOrderItemDTO]


class OrderItemDTO(BaseModel):
    product_id: UUID
    quantity: int
    price_snapshot: Decimal


class OrderDTO(BaseModel):
    id: UUID
    user_email: str
    status: str
    items_total: Decimal
    items: list[OrderItemDTO]
