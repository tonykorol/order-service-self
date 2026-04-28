from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from starlette.status import HTTP_200_OK, HTTP_201_CREATED, HTTP_404_NOT_FOUND, HTTP_409_CONFLICT

from src.admin.deps import verify_admin_secret
from src.products.deps import get_product_service
from src.products.dto import CreateProductDTO, UpdateProductDTO
from src.products.schemas import CreateProductRequest, ProductResponse, UpdateProductRequest
from src.products.service import ProductAlreadyExistError, ProductNotFoundError, ProductService

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(verify_admin_secret)])


@router.post(
    path="/products",
    response_model=ProductResponse,
    status_code=HTTP_201_CREATED,
)
async def create_product(
    body: CreateProductRequest, service: ProductService = Depends(get_product_service)
) -> ProductResponse:
    try:
        product = await service.create_product(
            CreateProductDTO(name=body.name, price=body.price, stock=body.stock, is_active=body.is_active)
        )
    except ProductAlreadyExistError:
        raise HTTPException(status_code=HTTP_409_CONFLICT, detail="Product already exists")

    return ProductResponse.model_validate(product)


@router.patch(path="/products/{product_id}", response_model=ProductResponse, status_code=HTTP_200_OK)
async def update_product(
    product_id: UUID, body: UpdateProductRequest, service: ProductService = Depends(get_product_service)
) -> ProductResponse:
    try:
        product = await service.update_product(
            product_id=product_id,
            dto=UpdateProductDTO(
                price=body.price,
                stock=body.stock,
                is_active=body.is_active,
            ),
        )
    except ProductNotFoundError:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    return ProductResponse.model_validate(product)
