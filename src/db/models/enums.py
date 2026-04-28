import enum


class OrderStatus(enum.StrEnum):
    created = "created"
    reserved = "reserved"
    payment_pending = "payment_pending"
    paid = "paid"
    canceled = "canceled"


class OutboxStatus(enum.StrEnum):
    pending = "pending"
    sent = "sent"
    dead = "dead"


class PaymentStatus(enum.StrEnum):
    pending = "pending"
    success = "success"
    failed = "failed"
