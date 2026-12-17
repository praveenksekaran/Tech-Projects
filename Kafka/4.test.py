# test_roundtrip.py
import json
from confluent_kafka import Producer, Consumer
from testcontainers.community.kafka import KafkaContainer

def test_produce_consume_roundtrip():
    with KafkaContainer() as kafka:
        bootstrap = kafka.get_bootstrap_server()

        p = Producer({"bootstrap.servers": bootstrap})
        p.produce("t1", key="k", value=json.dumps({"x": 1}))
        p.flush()

        c = Consumer({"bootstrap.servers": bootstrap, "group.id": "test", "auto.offset.reset": "earliest"})
        c.subscribe(["t1"])
        msg = None
        for _ in range(20):
            msg = c.poll(1.0)
            if msg and not msg.error():
                break
        c.close()

        assert msg is not None
        assert json.loads(msg.value()) == {"x": 1}