from decimal import Decimal

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from starlette.status import HTTP_400_BAD_REQUEST, HTTP_401_UNAUTHORIZED, HTTP_404_NOT_FOUND

from src.common.security import verify_hmac_signature
from src.config import settings
from src.orders.service import OrderNotFoundError
from src.payments.deps import get_payment_service
from src.payments.schemas import CreateFakePaymentRequest, CreateFakePaymentResponse, PaymentCallbackRequest
from src.payments.service import InvalidPaymentStatusError, PaymentNotFound, PaymentsService
from src.products.service import ProductNotFoundError

router = APIRouter(tags=["Payments"])


@router.post(path="/_fake_payment", response_model=CreateFakePaymentResponse)
async def create_fake_payment(
    body: CreateFakePaymentRequest, service: PaymentsService = Depends(get_payment_service)
) -> CreateFakePaymentResponse:
    try:
        payment = await service.create_fake_payment(order_id=body.order_id, amount=Decimal(body.amount))
    except OrderNotFoundError:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Order not found")

    return CreateFakePaymentResponse(payment_id=payment.id, status=payment.status)


@router.post(
    path="/payments/callback",
)
async def payment_callback(
    request: Request,
    x_signature: str | None = Header(default=None, alias="X-Signature"),
    service: PaymentsService = Depends(get_payment_service),
) -> dict[str, str]:
    raw_body = await request.body()

    if not x_signature or not verify_hmac_signature(
        payload=raw_body, signature=x_signature, secret=settings.PAYMENT_WEBHOOK_SECRET
    ):
        raise HTTPException(
            status_code=HTTP_401_UNAUTHORIZED,
            detail="Invalid signature",
        )

    body = PaymentCallbackRequest.model_validate_json(raw_body)

    try:
        await service.handle_callback(payment_id=body.payment_id, status=body.status)
    except PaymentNotFound:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Payment not found")
    except OrderNotFoundError:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Order not found")
    except ProductNotFoundError:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Product not found")
    except InvalidPaymentStatusError:
        raise HTTPException(status_code=HTTP_400_BAD_REQUEST, detail="Invalid payment status")

    return {"status": "ok"}
