''' CRUD operations using PyMaongo'''

from typing import Any


from enum import unique
from pickle import TRUE
from pymongo import ASCENDING, InsertOne, MongoClient
from pymongo.errors import DuplicateKeyError
from datetime import datetime, timezone

from pymongo.operations import DeleteOne, UpdateOne


client = MongoClient("mongodb://localhost:27017",serverSelectionTimeoutMS=5000)
db = client["shop"]

def crud_ops():
    customers = db["customers"]
    customers.create_index([("email",ASCENDING)], unique=True)

    # Create 
    try:
        res = customers.insert_one({
            "name":"ravi",
            "email": "ravi@mail.com",
            "created_at": datetime.now(timezone.utc)
        })
        print(f"customer: {res.inserted_id} created")

    except DuplicateKeyError:
        print(f"email already exists")

    # Read
    doc = customers.find({"email":"ravi@mail.com"})
    for c in customers.find({"country":"IN"}, {"name":1,"email":1}).sort("name",ASCENDING).limit(10):
        print(c)

    #Update
    r = customers.update_one({"email":"ravi@mail.com"},{"$set": {"country":"IN"}, "$inc": {"logins": 1}}, upsert=True)
    print(f" matched_count: {r.matched_count}, modified_count: {r.modified_count}")

    #Delete
    print(customers.delete_one({"email":"ravi@mail.com"}).deleted_count)

def bulk_ops():
    ops = [
        InsertOne({"sku":"sku-x1", "stock": 5}),
        UpdateOne({"sku":"SKU-00001"}, {"$inc":{"stock":-1}}),
        DeleteOne({"sku":"sku-old"})
    ]

    result = db.products.bulk_write(ops,ordered=False)
    print(result.bulk_api_result)

def pagination():
    # Skip/limit gets slow on deep pages 
    page = list[Any](db.orders.find().sort("_id", ASCENDING).skip(10_000).limit(20))
    print(page)

    #keyset ("Seek") pagination stays fast, remembers that last _id
    last_id = None
    for i in range(4):
        print(f"Page: {i+1}")        
        page_new = next_page(last_id, 5)
        for p in page_new:
            last_id = p["_id"]
            print(p["_id"])

def next_page(last_id:None, size:20):
    q = {"_id": {"$gt": last_id}} if last_id else {}
    return list(db.orders.find(q).sort("_id", ASCENDING).limit(size))

def aggregation():
    pipeline = [
        {"$match": {"status": "paid"}},
        {"$group": {"_id": "$customer_id", "spent": {"$sum": "$total"}}},
        {"$sort": {"spent":-1}},
        {"$limit": 5},
    ]

    for row in db.orders.aggregate(pipeline,allowDiskUse=True):
        print(row)

#crud_ops()
#bulk_ops()
#pagination()
aggregation()