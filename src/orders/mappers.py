from src.db.models.order import Order
from src.orders.dto import OrderDTO, OrderItemDTO


def order_to_dto(order: Order) -> OrderDTO:
    return OrderDTO(
        id=order.id,
        user_email=order.user_email,
        status=order.status.value,
        items_total=order.items_total,
        items=[
            OrderItemDTO(
                product_id=item.product_id,
                quantity=item.quantity,
                price_snapshot=item.price_snapshot,
            )
            for item in order.items
        ],
    )
