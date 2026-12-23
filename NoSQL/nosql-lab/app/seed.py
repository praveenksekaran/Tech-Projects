# seed.py
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from bson.decimal128 import Decimal128
from faker import Faker
from pymongo import MongoClient

fake = Faker()
client = MongoClient("mongodb://localhost:27017")
db = client["shop"]

def seed(n_customers=100, n_products=20, n_orders=500):
    db.customers.drop(); db.products.drop(); db.orders.drop()

    customers = [{
        "name": fake.name(),
        "email": fake.unique.email(),
        "country": random.choice(["IN", "US", "DE", "BR", "AE", "SG"]),
        "created_at": datetime.now(timezone.utc) - timedelta(days=random.randint(0, 900)),
        "tags": random.sample(["vip", "newsletter", "beta", "wholesale", "returning"], k=random.randint(0, 3)),
    } for _ in range(n_customers)]
    cust_ids = db.customers.insert_many(customers).inserted_ids

    products = [{
        "sku": f"SKU-{i:05d}",
        "name": fake.catch_phrase(),
        "category": random.choice(["books", "electronics", "home", "toys", "sports"]),
        "price": Decimal128(Decimal(str(round(random.uniform(5, 500), 2)))),
        "stock": random.randint(0, 500),
        "attrs": {"color": fake.color_name(), "weight_g": random.randint(50, 5000)},
    } for i in range(n_products)]
    products = [dict(p, _id=oid) for p, oid in zip(products, db.products.insert_many(products).inserted_ids)]

    orders = []
    for _ in range(n_orders):
        items = random.sample(products, k=random.randint(1, 4))
        lines = [{"product_id": p["_id"], "sku": p["sku"], "qty": random.randint(1, 5),
                  "unit_price": p["price"]} for p in items]
        total = sum(l["unit_price"].to_decimal() * l["qty"] for l in lines)
        orders.append({
            "customer_id": random.choice(cust_ids),
            "status": random.choice(["new", "paid", "shipped", "delivered", "cancelled"]),
            "placed_at": datetime.now(timezone.utc) - timedelta(days=random.randint(0, 365)),
            "lines": lines,
            "total": Decimal128(total),
        })
    db.orders.insert_many(orders)
    print({c: db[c].count_documents({}) for c in ("customers", "products", "orders")})

if __name__ == "__main__":
    seed()