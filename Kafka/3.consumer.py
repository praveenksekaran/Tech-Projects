import json
import threading
from confluent_kafka import Consumer, KafkaError

consumer = Consumer({"bootstrap.servers":"ec2-18-205-6-227.compute-1.amazonaws.com:9092",
"group.id":"billing-service",
"auto.offset.reset": "earliest",                # where to start if the group has no committed offset
"enable.auto.commit":False,                     # we commit manually (safer)
})

def getmsg_fromtopic(topic:str):
    
    consumer.subscribe([topic])

    try:
        while True:
            msg = consumer.poll(1.0)

            if msg is None:
                continue
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    continue
                raise Exception(msg.error())

            order = json.loads(msg.value())
            print(f"{msg.partition()}|{msg.offset()}|{msg.key()}:{order}")

            consumer.commit(message=msg, asynchronous=False)   # commit AFTER processing

    except KeyboardInterrupt:
        pass
    finally:
        consumer.close()

def getmsg_batchcommit(topic:str):
    
    consumer.subscribe([topic])
    BATCH = 2
    count = 0
    try:
        while True:
            msg = consumer.poll(1.0)

            if msg is None or msg.error():
                continue

            order = json.loads(msg.value())
            print(f"count:{count}|{msg.partition()}|{msg.offset()}|{msg.key()}:{order}")
            
            count += 1
            if count % BATCH == 0:
                consumer.commit(asynchronous=False)   # commit AFTER processing
                count = 0

    except KeyboardInterrupt:
        pass
    finally:
        consumer.close()

#getmsg_fromtopic("orders")
#getmsg_batchcommit("orders")

# Three consumers, one thread each, same topic, a different group id.
# Each group keeps its own offsets, so every consumer receives every message.

BROKER = "ec2-18-205-6-227.compute-1.amazonaws.com:9092"
stop = threading.Event()

def make_consumer(group_id: str) -> Consumer:
    return Consumer({
        "bootstrap.servers": BROKER,
        "group.id": group_id,
        "auto.offset.reset": "earliest",
        "enable.auto.commit": True,
    })

def consume(name: str, group_id: str, topic: str):
    consumer = make_consumer(group_id)
    consumer.subscribe([topic])
    try:
        while not stop.is_set():
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    continue
                print(f"{name} error: {msg.error()}")
                continue
            print(f"{name} [{group_id}]: {msg.partition()}|{msg.offset()}|{msg.key()}:{json.loads(msg.value())}")
    except Exception as e:
        print(f"{name} error: {e}")
    finally:
        consumer.close()

threads = [
    threading.Thread(target=consume, args=("consumer1", "billing-service", "orders"), name="consumer1"),
    threading.Thread(target=consume, args=("consumer2", "billing-service", "orders"), name="consumer2"),
    threading.Thread(target=consume, args=("consumer3", "payment-service", "orders"), name="consumer3"),
]

for thread in threads:
    thread.start()

try:
    for thread in threads:
        thread.join()
except KeyboardInterrupt:
    stop.set()
    for thread in threads:
        thread.join()
