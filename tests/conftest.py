from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from src.config import settings
from src.db.session import engine
from src.main import app
from src.orders.deps import get_order_rate_limiter


class NoopRateLimiter:
    async def check(self, key: str) -> None:
        return None


@pytest.fixture
async def async_client():
    app.dependency_overrides[get_order_rate_limiter] = lambda: NoopRateLimiter()

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        yield client

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.fixture
def product_factory(async_client: AsyncClient):
    async def _factory(
        stock: int = 10,
        price: str = "100.00",
        is_active: bool = True,
    ):
        response = await async_client.post(
            "/admin/products",
            headers={"X-Admin-Secret": settings.ADMIN_SECRET},
            json={
                "name": f"Test product {uuid4()}",
                "price": price,
                "stock": stock,
                "is_active": is_active,
            },
        )

        assert response.status_code == 201, response.text
        return response.json()

    return _factory


@pytest.fixture
async def product(product_factory):
    return await product_factory()


@pytest.fixture
async def order(async_client: AsyncClient, product):
    order_response = await async_client.post(
        "/orders",
        headers={"Idempotency-Key": f"test-key-{uuid4()}"},
        json={
            "user_email": f"user-{uuid4()}@test.com",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 1,
                }
            ],
        },
    )

    assert order_response.status_code == 201, order_response.text
    order_data = order_response.json()

    payment_response = await async_client.post(
        "/_fake_payment",
        json={
            "order_id": order_data["id"],
            "amount": order_data["items_total"],
        },
    )

    assert payment_response.status_code == 200, payment_response.text
    payment_data = payment_response.json()

    return {
        **order_data,
        "payment_id": payment_data["payment_id"],
    }
