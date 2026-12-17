from ast import Dict
import json
import random
from confluent_kafka import Producer
from collections import Counter, defaultdict

def delivery_report(err, msg):
    """ call once per message on Poll()/flush() """

    if err is not None:
        print(f"Failed to deliver. error: {err}")
    else:
        print(f"Delivered to {msg.topic()} [partition {msg.partition()}] @ offset {msg.offset()}")

order = {"order_id": 1002, "customer": "alice", "amount": 50.00}

def post_event():
    producer = Producer({"bootstrap.servers":"ec2-18-205-6-227.compute-1.amazonaws.com:9092"})
    try:
        producer.produce(
            topic="orders",
            key=str(order["customer"]),             # Same key as partition
            value=json.dumps(order).encode("utf-8"),
            on_delivery=delivery_report
        )
        producer.flush()    # block until all messages are delivered
    finally:
        producer.close()

def post_many_events():
    p = Producer({"bootstrap.servers": "ec2-18-205-6-227.compute-1.amazonaws.com:9092", "linger.ms": 10})
#   p = Producer({"bootstrap.servers": "localhost:9092","acks": "all","enable.idempotence": True,"compression.type": "lz4","linger.ms": 20,})

    customers = ["alice", "bob", "carol", "dave"]

    for i in range(10):
        msg = {"order_id": i, "customer": random.choice(customers), "amount": round(random.uniform(5, 200), 2)}
        while True:
            try:
                p.produce("orders", key=msg["customer"], value=json.dumps(msg), on_delivery=lambda e, m: e and print(e))
                break
            except BufferError:
                p.poll(0.5)          # local queue full: serve callbacks, then retry
        p.poll(0)                    # serve delivery callbacks without blocking

    p.flush()

event_count = [] #{"topic":"", "customer":"", "partition":""}
customers = ["India", "France", "Dutch", "Germany", "UnitedKingdom"]

def delivery_count_report(err, msg):
    if err is not None:
        print(f"Failed to deliver. error: {err}")
    else:
        #print(f"Delivered to {msg.topic()} [partition {msg.partition()}] @ offset {msg.offset()}")
        new_count = {"topic": msg.topic(), "customer": msg.key(), "partition": msg.partition()}
        event_count.append(new_count)

def print_count():
    # 5 customers x partitions 0, 1, 2 (topic was created with 3 partitions)
    grouped_counts = [[0, 0, 0] for _ in customers]
    for ec in event_count:
        key = ec["customer"]
        if isinstance(key, bytes):
            key = key.decode("utf-8")
        cust = customers.index(key)
        part = ec["partition"]
        grouped_counts[cust][part] += 1

    for i, counts in enumerate(grouped_counts):
        # print(counts) [0,1,0]
        parts = ", ".join(f"partition {p}: {n}" for p, n in enumerate(counts))
        print(f"{customers[i]}: {parts}")
       


def post_counts_events():
    p = Producer({"bootstrap.servers": "ec2-18-205-6-227.compute-1.amazonaws.com:9092", "linger.ms": 10})

    for i in range(10):
        msg = {"order_id": i, "customer": random.choice(customers), "amount": round(random.uniform(5, 200), 2)}
        while True:
            try:
                p.produce("orders", key=msg["customer"], value=json.dumps(msg), on_delivery=delivery_count_report)
                break
            except BufferError:
                p.poll(0.5)          # local queue full: serve callbacks, then retry
        p.poll(0)                   # serve delivery callbacks without blocking
    
    p.flush()
    print_count()

#post_event()
post_many_events()
#post_counts_events()