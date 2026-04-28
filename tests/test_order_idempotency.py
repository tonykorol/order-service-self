from uuid import uuid4

import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_create_order_idempotency(async_client: AsyncClient, product):
    payload = {
        "user_email": "user@test.com",
        "items": [
            {
                "product_id": str(product["id"]),
                "quantity": 1,
            }
        ],
    }

    headers = {"Idempotency-Key": f"test-key-{uuid4()}"}

    response1 = await async_client.post("/orders", json=payload, headers=headers)
    assert response1.status_code == 201

    data1 = response1.json()

    response2 = await async_client.post("/orders", json=payload, headers=headers)
    assert response2.status_code == 201

    data2 = response2.json()

    assert data1["id"] == data2["id"]

    product_response = await async_client.get("/products")
    stock = product_response.json()["items"][0]["stock"]

    assert stock == product["stock"] - 1
