from fastapi import APIRouter, Depends, Query

from src.products.deps import get_product_service
from src.products.dto import ProductFiltersDTO
from src.products.schemas import ProductListResponse, ProductResponse
from src.products.service import ProductService

router = APIRouter(prefix="/products", tags=["Products"])


@router.get(path="", response_model=ProductListResponse)
async def list_products(
    q: str | None = Query(default=None, min_length=1),
    is_active: bool | None = Query(default=None),
    cursor: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    service: ProductService = Depends(get_product_service),
) -> ProductListResponse:
    result = await service.list_products(ProductFiltersDTO(q=q, is_active=is_active, cursor=cursor, limit=limit))

    return ProductListResponse(
        items=[ProductResponse.model_validate(item) for item in result.items], next_cursor=result.next_cursor
    )
