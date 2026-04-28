from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from starlette.status import (
    HTTP_201_CREATED,
    HTTP_400_BAD_REQUEST,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
    HTTP_429_TOO_MANY_REQUESTS,
)

from src.orders.deps import get_order_rate_limiter, get_order_service
from src.orders.dto import CreateOrderDTO, CreateOrderItemDTO
from src.orders.schemas import CreateOrderRequest, OrderResponse
from src.orders.service import (
    EmptyOrderError,
    IdempotencyKeyConflictError,
    InsufficientStockError,
    OrderNotFoundError,
    OrderService,
    PaidOrderCanNotBeCanceledError,
    ProductInactiveError,
    ProductNotFoundError,
)
from src.redis.rate_limiter import RateLimitExceptedError, RedisSlidingWindowRateLimiter

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post(
    path="",
    response_model=OrderResponse,
    status_code=HTTP_201_CREATED,
)
async def create_order(
    body: CreateOrderRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: OrderService = Depends(get_order_service),
    rate_limiter: RedisSlidingWindowRateLimiter = Depends(get_order_rate_limiter),
) -> OrderResponse:
    if not idempotency_key:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST,
            detail="Idempotency-Key header is required",
        )

    try:
        await rate_limiter.check(str(body.user_email))
    except RateLimitExceptedError:
        raise HTTPException(
            status_code=HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many order requests",
        )

    try:
        order = await service.create_order(
            dto=CreateOrderDTO(
                user_email=str(body.user_email),
                items=[CreateOrderItemDTO(product_id=item.product_id, quantity=item.quantity) for item in body.items],
            ),
            idempotency_key=idempotency_key,
        )
    except EmptyOrderError:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST,
            detail="Order items are required",
        )
    except IdempotencyKeyConflictError:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT,
            detail="Idempotency key conflict",
        )
    except ProductNotFoundError:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    except ProductInactiveError:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT,
            detail="Product is inactive",
        )
    except InsufficientStockError:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT,
            detail="Insufficient stock",
        )

    return OrderResponse.model_validate(order)


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
)
async def get_order(
    order_id: UUID,
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order = await service.get_order(order_id)
    if order is None:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    return OrderResponse.model_validate(order)


@router.post(path="/{order_id}/cancel", response_model=OrderResponse)
async def cancel_order(
    order_id: UUID,
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    try:
        order = await service.cancel_order(order_id)
    except OrderNotFoundError:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND,
            detail="Order not found",
        )
    except PaidOrderCanNotBeCanceledError:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT,
            detail="Paid order can not be canceled",
        )
    except ProductNotFoundError:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    return OrderResponse.model_validate(order)
