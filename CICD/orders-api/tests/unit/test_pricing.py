import pytest

from app.pricing import calculate_total


@pytest.mark.parametrize(
    "qty, price, expected",
    [
        (1, 10.0, 10.0),  # no discount
        (9, 10.0, 90.0),  # upper edge of no-discount tier
        (10, 10.0, 95.0),  # 5% tier starts
        (99, 1.0, 94.05),  # upper edge of 5% tier
        (100, 10.0, 850.0),  # 15% tier starts
    ],
)
def test_tier_discounts(qty, price, expected):
    assert calculate_total(qty, price) == expected


@pytest.mark.parametrize("qty, price", [(0, 10.0), (-1, 10.0), (5, 0), (5, -2.5)])
def test_invalid_input_rejected(qty, price):
    with pytest.raises(ValueError):
        calculate_total(qty, price)