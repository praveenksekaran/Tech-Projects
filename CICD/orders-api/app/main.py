# file: app/main.py
"""Orders API: a tiny service used to practise CI/CD."""

import os
from itertools import count

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.pricing import calculate_total

app = FastAPI(title="orders-api")

# In-memory store keeps the lab simple. A real service would use RDS or DynamoDB,
# because ECS tasks are stateless and replaceable.
_ORDERS: dict[int, dict] = {}
_ids = count(1)


class OrderIn(BaseModel):
    item: str = Field(min_length=1, max_length=100)
    quantity: int = Field(gt=0, le=1000)
    unit_price: float = Field(gt=0)


@app.get("/health")
def health() -> dict:
    # GIT_SHA is baked into the image at build time; smoke tests assert it
    # to prove the *expected* build is running.
    return {"status": "ok", "version": os.getenv("GIT_SHA", "dev")}


@app.post("/orders", status_code=201)
def create_order(order: OrderIn) -> dict:
    order_id = next(_ids)
    record = {
        "id": order_id,
        **order.model_dump(),
        "total": calculate_total(order.quantity, order.unit_price),
    }
    _ORDERS[order_id] = record
    return record


@app.get("/orders/{order_id}")
def get_order(order_id: int) -> dict:
    try:
        return _ORDERS[order_id]
    except KeyError:
        raise HTTPException(status_code=404, detail="order not found") from None