import asyncio
from uuid import uuid4

import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_concurrent_reservation(async_client: AsyncClient, product_factory):
    product = await product_factory(stock=1)

    payload = {
        "user_email": f"user-{uuid4()}@test.com",
        "items": [
            {
                "product_id": str(product["id"]),
                "quantity": 1,
            }
        ],
    }

    async def create_order(key):
        return await async_client.post(
            "/orders",
            json=payload,
            headers={"Idempotency-Key": key},
        )

    responses = await asyncio.gather(
        create_order(f"key-{uuid4()}"),
        create_order(f"key-{uuid4()}"),
    )

    statuses = sorted([r.status_code for r in responses])

    assert statuses == [201, 409]
