''' 
Simple script to push and pull data from Kafka. 
'''

from ensurepip import bootstrap
import json
from kafka import KafkaProducer, KafkaConsumer
import kafka

BOOTSTRAP_SERVERS = ["ec2-18-205-6-227.compute-1.amazonaws.com:9092"]

def sendsimplemessage():
    _producer = KafkaProducer(
       bootstrap_servers = BOOTSTRAP_SERVERS       
    )
    _producer.send("test-events", b"This is a simple message")
    _producer.flush()

def sendjsonmessage():
    _producer = KafkaProducer(
       bootstrap_servers = BOOTSTRAP_SERVERS,
       value_serializer = lambda v: json.dumps(v).encode("utf-8")
    )
    _producer.send("json-events", {"event": "order_created", "amount":350})
    _producer.flush()

def getsimplemessage(topic:str):
    '''Read messages as plain text (any message can be decoded this way).'''
    _consumer = KafkaConsumer(
        topic,
        bootstrap_servers = BOOTSTRAP_SERVERS,
        auto_offset_reset = "earliest",
        group_id = "my-python-simple-group",
        value_deserializer = lambda m: m.decode("utf-8"),
    )
    print("Waiting for simple messages... (Ctrl+C to stop)")
    try:
        for message in _consumer:
            print(f"partition: {message.partition} | offset: {message.offset} | Value: {message.value}")
    except KeyboardInterrupt:
        pass
    finally:
        _consumer.close()

def getjsonmessage(topic:str):
    '''Read JSON messages as Python dicts, skipping anything that is not JSON.'''
    _consumer = KafkaConsumer(
        topic,
        bootstrap_servers = BOOTSTRAP_SERVERS,
        auto_offset_reset = "earliest",
        group_id = "my-python-json-group",
        value_deserializer = lambda m: json.loads(m.decode("utf-8")),
    )
    print("Waiting for JSON messages... (Ctrl+C to stop)")
    try:
        for message in _consumer:            
            data = message.value
            print(f"partition: {message.partition} | offset: {message.offset} | "
                  f"event: {data.get('event')} | amount: {data.get('amount')}")
    except KeyboardInterrupt:
        pass
    finally:
        _consumer.close()


#sendsimplemessage()
#sendmessage()
#getsimplemessage("orders")
getjsonmessage("orders")

