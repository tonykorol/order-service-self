import hashlib
import hmac
import json

import pytest
from httpx import AsyncClient

from src.config import settings


def sign(payload: bytes, secret: str) -> str:
    return hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


@pytest.mark.anyio
async def test_payment_success(
    async_client: AsyncClient,
    order,
):
    raw = json.dumps(
        {
            "payment_id": order["payment_id"],
            "status": "success",
        },
        separators=(",", ":"),
    ).encode()

    signature = sign(raw, settings.PAYMENT_WEBHOOK_SECRET)

    response = await async_client.post(
        "/payments/callback",
        content=raw,
        headers={
            "Content-Type": "application/json",
            "X-Signature": signature,
        },
    )

    assert response.status_code == 200, response.text

    order_resp = await async_client.get(f"/orders/{order['id']}")
    assert order_resp.status_code == 200
    assert order_resp.json()["status"] == "paid"
