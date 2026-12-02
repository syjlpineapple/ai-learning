import pytest
from pydantic import ValidationError

from python.day24.models import Order


def test_order():
    order_data = {
        "order_id": 1001,
        "user": {
            "name": "jack",
            "email": "jack@gmail.com"
        },
        "products": [
            {"product_name": "iPhone", "price": 5999}
        ]
    }

    order = Order.model_validate(order_data)

    assert order.user.name == "jack"
    assert order.user.email == "jack@gmail.com"
    assert order.products[0].product_name == "iPhone"
    assert order.products[1].price == 12999


def test_invalid_price():
    with pytest.raises(ValidationError):
        Order(
            order_id=1001,
            user={"name": "jack", "email": "jack@gmail.com"},
            products=[
                {"product_name": "iPhone", "price": -100}
            ]
        )


def test_invalid_username():
    with pytest.raises(ValidationError):
        Order(
            order_id=1001,
            user={"name": "a", "email": "jack@gmail.com"},
            products=[
                {"product_name": "iPhone", "price": 5999}
            ]
        )