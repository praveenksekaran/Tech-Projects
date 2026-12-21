# file: app/pricing.py
"""Pricing rules: volume discounts."""


def calculate_total(quantity: int, unit_price: float) -> float:
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    if unit_price <= 0:
        raise ValueError("unit_price must be positive")

    subtotal = quantity * unit_price
    if quantity >= 100:
        discount = 0.15
    elif quantity >= 10:
        discount = 0.05
    else:
        discount = 0.0
    return round(subtotal * (1 - discount), 2)