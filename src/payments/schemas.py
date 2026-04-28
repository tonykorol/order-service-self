from uuid import UUID

from pydantic import BaseModel


class CreateFakePaymentRequest(BaseModel):
    order_id: UUID
    amount: str


class CreateFakePaymentResponse(BaseModel):
    payment_id: UUID
    status: str


class PaymentCallbackRequest(BaseModel):
    payment_id: UUID
    status: str
