import uuid
from decimal import Decimal

from pydantic import BaseModel


class CreateProductDTO(BaseModel):
    name: str
    price: Decimal
    stock: int
    is_active: bool


class UpdateProductDTO(BaseModel):
    price: Decimal | None = None
    stock: int | None = None
    is_active: bool | None = None


class ProductDTO(BaseModel):
    id: uuid.UUID
    name: str
    price: Decimal
    stock: int
    is_active: bool


class ProductFiltersDTO(BaseModel):
    q: str | None = None
    is_active: bool | None = None
    cursor: str | None = None
    limit: int = 20


class ProductListDTO(BaseModel):
    items: list[ProductDTO]
    next_cursor: str | None = None
