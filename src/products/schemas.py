import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CreateProductRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    stock: int = Field(ge=0)
    is_active: bool = True


class UpdateProductRequest(BaseModel):
    price: Decimal | None = Field(None, gt=0, max_digits=12, decimal_places=2)
    stock: int | None = Field(None, ge=0)
    is_active: bool | None = None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    price: Decimal
    stock: int
    is_active: bool


class ProductListResponse(BaseModel):
    items: list[ProductResponse]
    next_cursor: str | None = None
