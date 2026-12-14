# Apache Kafka: From Basics to Advanced (Hands-On with Python)

A structured learning path. Every module has **concepts → hands-on code → exercises**. Work through the modules in order; each one assumes the previous.

**Suggested pace:** 4–6 weeks at ~1 hour/day. Modules 0–5 give you a working foundation; 6–10 make you production-capable.

---

## Table of Contents

0. [Roadmap & Prerequisites](#module-0-roadmap--prerequisites)
1. [What is Kafka and Why Use It?](#module-1-what-is-kafka-and-why-use-it)
2. [Core Concepts](#module-2-core-concepts)
3. [Local Setup (Docker, KRaft mode)](#module-3-local-setup)
4. [Python Producers](#module-4-python-producers)
5. [Python Consumers & Consumer Groups](#module-5-python-consumers--consumer-groups)
6. [Partitions, Replication & Reliability](#module-6-partitions-replication--reliability)
7. [Delivery Semantics, Idempotence & Transactions](#module-7-delivery-semantics-idempotence--transactions)
8. [Schemas & Serialization](#module-8-schemas--serialization)
9. [Kafka Connect & Stream Processing](#module-9-kafka-connect--stream-processing)
10. [Operations, Security & Performance Tuning](#module-10-operations-security--performance-tuning)
11. [Design Patterns](#module-11-design-patterns)
12. [Testing](#module-12-testing)
13. [Capstone Projects](#module-13-capstone-projects)
14. [Cheat Sheets & Resources](#module-14-cheat-sheets--resources)

---

## Module 0: Roadmap & Prerequisites

**You should know:** basic Python, basic command line, what a database and a message queue are. Docker installed is strongly recommended.

| Level | Modules | Outcome |
|---|---|---|
| Beginner | 1–5 | Run Kafka locally, produce/consume, understand groups and offsets |
| Intermediate | 6–8 | Reason about durability, ordering, exactly-once, schemas |
| Advanced | 9–11 | Connect, streams, ops, tuning, architectural patterns |
| Practitioner | 12–13 | Test and build end-to-end systems |

**Python library used throughout:** [`confluent-kafka`](https://github.com/confluentinc/confluent-kafka-python) (wraps the fast C library `librdkafka`; it's the most complete and production-grade Python client).

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install confluent-kafka
```

---

## Module 1: What is Kafka and Why Use It?

**Apache Kafka** is a distributed, durable, append-only **event log**. Producers write events to it; consumers read them, independently and at their own pace. Events are retained for a configurable time (or forever), so they can be **replayed**.

### Why not just a database or a classic queue (RabbitMQ/SQS)?

| | Classic queue | Kafka |
|---|---|---|
| Message after being read | Usually deleted | Retained (time/size based) |
| Replay old data | No | Yes (reset offset) |
| Multiple independent consumers | Needs fan-out setup | Native (consumer groups) |
| Throughput | Moderate | Very high (millions msg/s per cluster) |
| Ordering | Per queue | Per partition |

### Typical use cases
- Event streaming / activity tracking (clickstreams, IoT)
- Log and metrics aggregation
- Decoupling microservices (event-driven architecture)
- Change Data Capture (database → Kafka → warehouse/search)
- Real-time analytics and stream processing
- Event sourcing

### Mental model
> Think of a topic as a **commit log file** that many readers can read at different positions. Writers only append. Readers keep a bookmark (**offset**).

---

## Module 2: Core Concepts

Learn these terms precisely, since everything else builds on them.

| Concept | Meaning |
|---|---|
| **Broker** | A Kafka server. A cluster has many brokers. |
| **Topic** | A named stream of events (e.g. `orders`). |
| **Partition** | A topic is split into N partitions; each is an ordered, immutable log. Unit of parallelism and ordering. |
| **Offset** | Sequential ID of a record within a partition (0, 1, 2, ...). |
| **Record (message)** | `key`, `value`, `headers`, `timestamp`. |
| **Producer** | Client that writes records to topics. |
| **Consumer** | Client that reads records from topics. |
| **Consumer group** | A set of consumers sharing the work of a topic. Each partition is read by **exactly one** consumer in a group at a time. |
| **Replication factor** | How many brokers hold a copy of each partition. |
| **Leader / Follower** | Each partition has one leader (serves reads/writes) and followers (replicate). |
| **ISR** | In-Sync Replicas: followers that are caught up with the leader. |
| **Controller** | Manages cluster metadata (leader election, etc.). Modern Kafka uses **KRaft** (no ZooKeeper). |
| **Retention** | How long or how much data a topic keeps (`retention.ms`, `retention.bytes`). |
| **Log compaction** | Alternative retention: keep only the latest record per key. |

### Key rules to memorize
1. **Ordering is guaranteed only within a partition**, not across a topic.
2. **Same key → same partition** (with default partitioner), so per-key ordering is preserved.
3. **Max parallelism of a consumer group = number of partitions.** Extra consumers sit idle.
4. Consumers **pull**; brokers don't push.
5. Offsets are tracked **per consumer group, per partition** (stored in the internal `__consumer_offsets` topic).

```
Topic: orders (3 partitions)

P0: [0][1][2][3][4] ──▶ appended here
P1: [0][1][2][3]
P2: [0][1][2][3][4][5]

Consumer group "billing":   C1←P0   C2←P1   C3←P2
Consumer group "analytics": C1←P0,P1,P2        (independent offsets!)
```

---

## Module 3: Local Setup

Kafka 4.x runs **without ZooKeeper** (KRaft mode). Single-node dev setup with Docker:

### `docker-compose.yml`

```yaml
services:
  kafka:
    image: apache/kafka:latest
    container_name: kafka
    ports:
      - "9092:9092"
    environment:
      KAFKA_NODE_ID: 1
      KAFKA_PROCESS_ROLES: broker,controller
      KAFKA_LISTENERS: PLAINTEXT://:9092,CONTROLLER://:9093
      KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://localhost:9092
      KAFKA_CONTROLLER_LISTENER_NAMES: CONTROLLER
      KAFKA_LISTENER_SECURITY_PROTOCOL_MAP: CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT
      KAFKA_CONTROLLER_QUORUM_VOTERS: 1@localhost:9093
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_MIN_ISR: 1
      KAFKA_GROUP_INITIAL_REBALANCE_DELAY_MS: 0
```

```bash
docker compose up -d
docker logs kafka | tail      # wait for "Kafka Server started"
```

> Tip: pin a specific version tag (e.g. `apache/kafka:3.9.0`) in real projects instead of `latest`.

### CLI warm-up (run inside the container)

```bash
docker exec -it kafka bash
cd /opt/kafka/bin

# Create a topic
./kafka-topics.sh --bootstrap-server localhost:9092 --create \
  --topic orders --partitions 3 --replication-factor 1

# List / describe
./kafka-topics.sh --bootstrap-server localhost:9092 --list
./kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic orders

# Produce (type lines, Ctrl+C to exit)
./kafka-console-producer.sh --bootstrap-server localhost:9092 --topic orders

# Consume from the beginning (in another terminal)
./kafka-console-consumer.sh --bootstrap-server localhost:9092 \
  --topic orders --from-beginning
```

### Creating topics from Python (AdminClient)

```python
from confluent_kafka.admin import AdminClient, NewTopic

admin = AdminClient({"bootstrap.servers": "localhost:9092"})

topics = [NewTopic("orders", num_partitions=3, replication_factor=1)]
futures = admin.create_topics(topics)

for topic, f in futures.items():
    try:
        f.result()                      # raises on failure
        print(f"Created topic {topic}")
    except Exception as e:
        print(f"Failed to create {topic}: {e}")

# List topics and partition counts
md = admin.list_topics(timeout=10)
for name, t in md.topics.items():
    print(name, "partitions:", len(t.partitions))
```

**Exercise 3:** Create a topic `events` with 6 partitions, describe it with the CLI, and note which broker is the leader of each partition.

---

## Module 4: Python Producers

### 4.1 Minimal producer

```python
import json
from confluent_kafka import Producer

producer = Producer({"bootstrap.servers": "localhost:9092"})

def delivery_report(err, msg):
    """Called once per message, from producer.poll()/flush()."""
    if err is not None:
        print(f"Delivery failed: {err}")
    else:
        print(f"Delivered to {msg.topic()} [partition {msg.partition()}] @ offset {msg.offset()}")

order = {"order_id": 1001, "customer": "alice", "amount": 49.99}

producer.produce(
    topic="orders",
    key=str(order["customer"]),                 # same key -> same partition
    value=json.dumps(order).encode("utf-8"),
    on_delivery=delivery_report,
)

producer.flush()   # block until all messages are delivered
```

**Important:** `produce()` is **asynchronous**; it only enqueues. Delivery callbacks fire during `poll()` or `flush()`. Always `flush()` before exiting.

### 4.2 Producing many messages properly

```python
import json, random, time
from confluent_kafka import Producer

p = Producer({"bootstrap.servers": "localhost:9092", "linger.ms": 10})

customers = ["alice", "bob", "carol", "dave"]

for i in range(100):
    msg = {"order_id": i, "customer": random.choice(customers), "amount": round(random.uniform(5, 200), 2)}
    while True:
        try:
            p.produce("orders", key=msg["customer"], value=json.dumps(msg), on_delivery=lambda e, m: e and print(e))
            break
        except BufferError:
            p.poll(0.5)          # local queue full: serve callbacks, then retry
    p.poll(0)                    # serve delivery callbacks without blocking

p.flush()
```

### 4.3 Important producer configs

| Config | What it does | Typical value |
|---|---|---|
| `acks` | Who must confirm a write: `0` none, `1` leader, `all` all ISR | `all` for durability |
| `enable.idempotence` | Prevents duplicates from retries | `true` |
| `retries` / `delivery.timeout.ms` | How long to keep retrying | defaults are fine |
| `linger.ms` | Wait to batch more records | 5–50 for throughput |
| `batch.size` | Max batch size in bytes | 64KB–256KB for throughput |
| `compression.type` | `none`, `gzip`, `snappy`, `lz4`, `zstd` | `lz4` or `zstd` |
| `max.in.flight.requests.per.connection` | Parallel unacked requests | ≤5 with idempotence |

**Safe, durable producer:**

```python
durable_producer = Producer({
    "bootstrap.servers": "localhost:9092",
    "acks": "all",
    "enable.idempotence": True,
    "compression.type": "lz4",
    "linger.ms": 20,
})
```

### 4.4 How partitions are chosen
- Key provided → `hash(key) % num_partitions` (consistent: same key, same partition).
- No key → records are spread across partitions (sticky batching).
- You can force a partition: `producer.produce(topic, value=..., partition=2)`.

### 4.5 Headers

```python
producer.produce("orders", value=b"...", headers={"trace-id": b"abc-123", "source": b"web"})
```

**Exercise 4:** Produce 1,000 messages with 5 different keys to a 3-partition topic. In your delivery callback, tally how many messages went to each partition and verify that each key always maps to one partition.

---

## Module 5: Python Consumers & Consumer Groups

### 5.1 Minimal consumer

```python
import json
from confluent_kafka import Consumer, KafkaError

consumer = Consumer({
    "bootstrap.servers": "localhost:9092",
    "group.id": "billing-service",
    "auto.offset.reset": "earliest",     # where to start if the group has no committed offset
    "enable.auto.commit": False,         # we commit manually (safer)
})

consumer.subscribe(["orders"])

try:
    while True:
        msg = consumer.poll(1.0)         # wait up to 1s
        if msg is None:
            continue
        if msg.error():
            if msg.error().code() == KafkaError._PARTITION_EOF:
                continue
            raise Exception(msg.error())

        order = json.loads(msg.value())
        print(f"[{msg.partition()}:{msg.offset()}] key={msg.key()} value={order}")

        # ...process the message (DB write, API call, etc.)...

        consumer.commit(message=msg, asynchronous=False)   # commit AFTER processing
except KeyboardInterrupt:
    pass
finally:
    consumer.close()                     # leaves the group cleanly, commits final offsets
```

### 5.2 Offsets & commit strategies

| Strategy | Behavior | Risk |
|---|---|---|
| Auto commit (`enable.auto.commit=true`) | Commits periodically in the background | Can lose or duplicate messages on crash |
| Manual commit **after** processing | At-least-once | Duplicates possible on crash → make processing idempotent |
| Manual commit **before** processing | At-most-once | Data loss on crash |
| Transactional (Module 7) | Exactly-once for Kafka→Kafka | More complexity |

**Batch commit pattern (faster than committing every message):**

```python
BATCH = 100
count = 0
while True:
    msg = consumer.poll(1.0)
    if msg is None or msg.error():
        continue
    process(msg)
    count += 1
    if count % BATCH == 0:
        consumer.commit(asynchronous=False)   # commits the latest consumed offsets
```

### 5.3 Consumer groups and rebalancing

Run the consumer script in **three terminals** with the same `group.id`:
- Partitions are split among them (3 partitions → one each).
- Kill one → a **rebalance** hands its partitions to the others.
- Start a 4th → it gets nothing (more consumers than partitions).

Observe rebalances with callbacks:

```python
def on_assign(consumer, partitions):
    print("Assigned:", [(p.topic, p.partition) for p in partitions])

def on_revoke(consumer, partitions):
    print("Revoked:", [(p.topic, p.partition) for p in partitions])
    consumer.commit(asynchronous=False)       # commit before losing partitions

consumer.subscribe(["orders"], on_assign=on_assign, on_revoke=on_revoke)
```

Relevant configs:
- `partition.assignment.strategy`: `cooperative-sticky` gives incremental rebalances with less disruption than the older eager protocol.
- `session.timeout.ms`, `heartbeat.interval.ms`: failure detection.
- `max.poll.interval.ms`: if your processing takes longer than this between `poll()` calls, you are kicked out of the group.

### 5.4 Seeking, replay and manual assignment

```python
from confluent_kafka import TopicPartition

# Read a specific partition from a specific offset, with no group management
consumer.assign([TopicPartition("orders", 0, 10)])

# Rewind to the beginning
consumer.seek(TopicPartition("orders", 0, 0))

# Find offsets by timestamp (replay "since 1 hour ago")
import time
ts_ms = int((time.time() - 3600) * 1000)
offsets = consumer.offsets_for_times([TopicPartition("orders", 0, ts_ms)])
consumer.assign(offsets)
```

Reset a group's offsets via CLI (group must be inactive):

```bash
./kafka-consumer-groups.sh --bootstrap-server localhost:9092 \
  --group billing-service --topic orders --reset-offsets --to-earliest --execute
```

### 5.5 Monitoring consumer lag

```bash
./kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group billing-service
# Columns: CURRENT-OFFSET, LOG-END-OFFSET, LAG
```

**Lag = log-end-offset − committed offset.** Growing lag means consumers can't keep up.

**Exercise 5:** Run 2 consumers in one group and 1 consumer in a different group on the same topic while a producer runs. Confirm the two groups each receive **all** messages while consumers within a group **split** them.

---

## Module 6: Partitions, Replication & Reliability

### 6.1 Replication in a nutshell

```
Partition 0:  Leader on Broker 1   Followers on Broker 2, 3
              ISR = {1, 2, 3}
```

- Producers write to the **leader**; followers pull from it.
- If the leader dies, a new leader is elected **from the ISR**.
- A record is **committed** once all ISR members have it, and only committed records are visible to consumers.

### 6.2 The durability trio

| Setting | Level | Value for no-data-loss |
|---|---|---|
| `replication.factor` | topic | 3 |
| `min.insync.replicas` | topic/broker | 2 |
| `acks` | producer | `all` |

With RF=3, `min.insync.replicas=2`, `acks=all`: you can lose **one** broker with no data loss and no downtime for writes. If only 1 replica is in sync, the producer gets `NotEnoughReplicas` (Kafka chooses consistency over availability).

Create such a topic:

```python
NewTopic("payments", num_partitions=6, replication_factor=3,
         config={"min.insync.replicas": "2", "retention.ms": str(7*24*3600*1000)})
```

### 6.3 Choosing the number of partitions
- Partitions = max consumer parallelism, so size for **peak consumer count** and throughput.
- More partitions → more open files, more rebalance cost, higher end-to-end latency in extreme cases.
- You can **increase** partitions later, but not decrease. Increasing breaks key→partition mapping for new records (ordering for a key may be split across old/new placement).
- Rule of thumb: start with 6–12 for moderate topics; measure throughput per partition (producer and consumer) and divide target throughput by it.

### 6.4 Retention vs. Log Compaction

```python
# Time-based retention (default delete policy)
{"cleanup.policy": "delete", "retention.ms": "604800000"}   # 7 days

# Compacted topic: keeps the LAST value per key (e.g. "current state of user profile")
{"cleanup.policy": "compact", "min.cleanable.dirty.ratio": "0.1"}
# A record with key=K and value=None (a "tombstone") deletes K after compaction
```

### 6.5 Altering topic configs from Python

```python
from confluent_kafka.admin import AdminClient, ConfigResource

admin = AdminClient({"bootstrap.servers": "localhost:9092"})
res = ConfigResource(ConfigResource.Type.TOPIC, "orders", set_config={"retention.ms": "86400000"})
for r, f in admin.alter_configs([res]).items():
    f.result()
```

### 6.6 Storage internals (good to know)
Each partition is a directory of **segment files** (`.log`, `.index`, `.timeindex`). Kafka is fast because of sequential disk I/O, the OS page cache, batching, compression, and zero-copy transfer (`sendfile`).

**Exercise 6:** (Needs 3 brokers; use a 3-node compose file or Strimzi/Confluent Docker examples.) Create an RF=3 topic, produce continuously, stop the leader broker, and observe leader re-election with `--describe`.

---

## Module 7: Delivery Semantics, Idempotence & Transactions

### 7.1 The three semantics

| Semantics | Meaning | How |
|---|---|---|
| At-most-once | May lose, never duplicate | Commit before processing |
| **At-least-once** (default mindset) | Never lose, may duplicate | Commit after processing |
| **Exactly-once** | No loss, no duplicates | Idempotent producer + transactions (within Kafka); idempotent sinks otherwise |

### 7.2 Idempotent producer
`enable.idempotence=true` gives each producer a Producer ID and per-partition sequence numbers. The broker discards duplicates caused by retries. **Always enable it** (it's the default in recent clients, but set it explicitly).

### 7.3 Transactions: atomic consume → process → produce

This is the classic "exactly-once" pattern for stream-processing apps: read from `orders`, write enriched results to `orders-enriched`, and commit the consumer offsets **in the same transaction**.

```python
import json
from confluent_kafka import Consumer, Producer, TopicPartition

consumer = Consumer({
    "bootstrap.servers": "localhost:9092",
    "group.id": "enricher",
    "auto.offset.reset": "earliest",
    "enable.auto.commit": False,
    "isolation.level": "read_committed",     # only read committed transactional data
})
consumer.subscribe(["orders"])

producer = Producer({
    "bootstrap.servers": "localhost:9092",
    "transactional.id": "enricher-1",        # must be unique & stable per producer instance
})
producer.init_transactions()

try:
    while True:
        msg = consumer.poll(1.0)
        if msg is None or msg.error():
            continue

        producer.begin_transaction()
        try:
            order = json.loads(msg.value())
            order["amount_with_tax"] = round(order["amount"] * 1.18, 2)
            producer.produce("orders-enriched", key=msg.key(), value=json.dumps(order))

            # Commit the input offset (+1 = next to read) atomically with the output
            offsets = [TopicPartition(msg.topic(), msg.partition(), msg.offset() + 1)]
            producer.send_offsets_to_transaction(offsets, consumer.consumer_group_metadata())
            producer.commit_transaction()
        except Exception as e:
            print("Aborting:", e)
            producer.abort_transaction()
            # then seek consumer back to last committed offsets (omitted for brevity)
finally:
    consumer.close()
```

**Important caveats**
- Exactly-once applies to **Kafka → Kafka**. If you write to an external DB/API, you need **idempotent writes** (upsert by a unique key / dedupe table) or the **outbox pattern** (Module 11).
- Downstream consumers must use `isolation.level=read_committed` to skip aborted data.

### 7.4 Idempotent consumer (for external side effects)

```python
processed_ids = set()   # in production: DB table with a UNIQUE constraint, or Redis SETNX

def handle(msg):
    event_id = msg.headers_dict().get("event-id") if hasattr(msg, "headers_dict") else None
    # Simplified: derive a deterministic ID from topic/partition/offset or a business key
    dedupe_key = (msg.topic(), msg.partition(), msg.offset())
    if dedupe_key in processed_ids:
        return
    do_side_effect(msg)
    processed_ids.add(dedupe_key)
```

**Exercise 7:** Make a consumer that intentionally crashes after processing but before committing. Restart it and observe duplicates (at-least-once). Then add deduplication and show the duplicates are ignored.

---

## Module 8: Schemas & Serialization

Raw bytes are flexible but fragile. Production systems use a **schema** and a **Schema Registry** so producers and consumers agree on structure and can evolve it safely.

### 8.1 Options

| Format | Pros | Cons |
|---|---|---|
| JSON | Human-readable, easy | Big, no enforced schema |
| **Avro** | Compact, great schema evolution, popular with Kafka | Needs registry/schema |
| **Protobuf** | Compact, strong typing, cross-language | Needs `.proto` toolchain |
| JSON Schema | JSON + validation | Larger than binary |

### 8.2 Schema Registry basics
- Stores versioned schemas per **subject** (usually `<topic>-value`).
- Messages carry a small **schema ID** (5-byte prefix: magic byte + 4-byte ID), not the full schema.
- **Compatibility modes:** `BACKWARD` (default; new consumers read old data), `FORWARD`, `FULL`, `NONE`. Safe changes: add a field **with a default**, remove an optional field.

### 8.3 Avro with Schema Registry in Python

```bash
pip install "confluent-kafka[avro,schemaregistry]"
```

```python
from confluent_kafka import Producer
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroSerializer
from confluent_kafka.serialization import SerializationContext, MessageField, StringSerializer

schema_str = """
{
  "type": "record",
  "name": "Order",
  "fields": [
    {"name": "order_id", "type": "int"},
    {"name": "customer", "type": "string"},
    {"name": "amount", "type": "double"},
    {"name": "coupon", "type": ["null", "string"], "default": null}
  ]
}
"""

sr = SchemaRegistryClient({"url": "http://localhost:8081"})
avro_serializer = AvroSerializer(sr, schema_str)
key_serializer = StringSerializer("utf_8")

p = Producer({"bootstrap.servers": "localhost:9092"})
order = {"order_id": 1, "customer": "alice", "amount": 12.5, "coupon": None}

p.produce(
    "orders-avro",
    key=key_serializer(order["customer"]),
    value=avro_serializer(order, SerializationContext("orders-avro", MessageField.VALUE)),
)
p.flush()
```

Consumer side:

```python
from confluent_kafka import Consumer
from confluent_kafka.schema_registry.avro import AvroDeserializer
from confluent_kafka.serialization import SerializationContext, MessageField

deserializer = AvroDeserializer(sr)   # fetches writer schema from the registry by ID
c = Consumer({"bootstrap.servers": "localhost:9092", "group.id": "avro-demo", "auto.offset.reset": "earliest"})
c.subscribe(["orders-avro"])

msg = c.poll(5)
if msg and not msg.error():
    print(deserializer(msg.value(), SerializationContext(msg.topic(), MessageField.VALUE)))
```

Add a Schema Registry to your compose file (Confluent's image, `confluentinc/cp-schema-registry`, or the open-source alternative **Apicurio**), pointing at your broker.

**Exercise 8:** Register v1 of a schema, produce data, then evolve the schema (add `coupon` with default) and confirm old consumers keep working. Then try an **incompatible** change and watch the registry reject it.

---

## Module 9: Kafka Connect & Stream Processing

### 9.1 Kafka Connect
A framework for moving data **in and out** of Kafka without writing code.

- **Source connectors:** DB/files/APIs → Kafka (e.g. Debezium for CDC from Postgres/MySQL).
- **Sink connectors:** Kafka → Elasticsearch, S3, JDBC, BigQuery, Snowflake...
- Runs as a cluster of workers; you manage connectors through a **REST API**.
- **SMTs** (Single Message Transforms) do light per-record changes (rename fields, mask data, route).

Create a connector from Python via the REST API (example: file source, default port 8083):

```python
import requests, json

connector = {
    "name": "file-source-demo",
    "config": {
        "connector.class": "org.apache.kafka.connect.file.FileStreamSourceConnector",
        "tasks.max": "1",
        "file": "/tmp/input.txt",
        "topic": "file-lines",
    },
}
r = requests.post("http://localhost:8083/connectors",
                  headers={"Content-Type": "application/json"}, data=json.dumps(connector))
print(r.status_code, r.json())

print(requests.get("http://localhost:8083/connectors/file-source-demo/status").json())
```

**Debezium CDC idea:** every INSERT/UPDATE/DELETE in Postgres becomes an event in a topic, with before/after images. This is how you keep search indexes, caches, and warehouses in sync without dual writes.

### 9.2 Stream processing: the landscape

| Tool | Language | Notes |
|---|---|---|
| **Kafka Streams** | Java/Scala | Library (not a cluster), exactly-once, state stores, windows, joins |
| **ksqlDB** | SQL | SQL over streams, runs as a server |
| **Apache Flink** | Java/Python (PyFlink)/SQL | Powerful, large-scale, rich time semantics |
| **Quix Streams** | Python | Kafka Streams-like API in pure Python |
| **Faust-streaming** | Python | Community fork of Faust |
| Plain consumer/producer | Any | Simple transforms (Module 7) |

Core stream-processing concepts (language-independent):
- **Stateless:** map, filter, flatMap.
- **Stateful:** aggregations, joins, deduplication, backed by a **state store** that is itself backed up to a Kafka changelog topic.
- **KStream vs KTable:** stream = every event; table = latest value per key (a compacted view).
- **Windowing:** tumbling, hopping, sliding, session windows.
- **Time:** *event time* (when it happened) vs *processing time* (when you saw it); late data and **watermarks**.
- **Joins:** stream–stream (windowed), stream–table (enrichment), table–table.

### 9.3 A hand-rolled windowed aggregation in plain Python (to build intuition)

```python
import json
from collections import defaultdict
from confluent_kafka import Consumer

WINDOW_SEC = 60
totals = defaultdict(float)      # (customer, window_start) -> sum(amount)

c = Consumer({"bootstrap.servers": "localhost:9092", "group.id": "windowed-sum",
              "auto.offset.reset": "earliest"})
c.subscribe(["orders"])

while True:
    m = c.poll(1.0)
    if m is None or m.error():
        continue
    order = json.loads(m.value())
    ts_ms = m.timestamp()[1]                       # event timestamp (ms)
    window_start = (ts_ms // 1000 // WINDOW_SEC) * WINDOW_SEC
    totals[(order["customer"], window_start)] += order["amount"]
    print(dict(totals))
```

This ignores fault tolerance (state lost on restart) and late events; that's exactly what frameworks like Kafka Streams/Flink solve with durable state stores and watermarks.

### 9.4 Stream processing with Quix Streams (Python)

```bash
pip install quixstreams
```

```python
from datetime import timedelta
from quixstreams import Application

app = Application(broker_address="localhost:9092", consumer_group="quix-demo",
                  auto_offset_reset="earliest")

orders = app.topic("orders", value_deserializer="json")
sdf = app.dataframe(orders)

# Sum order amount per customer in 1-minute tumbling windows
sdf = (
    sdf.tumbling_window(duration_ms=timedelta(minutes=1))
       .reduce(reducer=lambda acc, row: acc + row["amount"], initializer=lambda row: row["amount"])
       .final()
)
sdf.print()

if __name__ == "__main__":
    app.run()
```

> The Quix Streams API evolves quickly; check its docs for the exact current method signatures if the snippet above differs from your installed version.

**Exercise 9:** Set up Postgres + Debezium + Kafka Connect (the Debezium "tutorial" compose file helps). Insert/update rows and watch the change events arrive in a topic. Write a Python consumer that keeps an in-memory replica of the table.

---

## Module 10: Operations, Security & Performance Tuning

### 10.1 What to monitor

| Metric | Why |
|---|---|
| **Consumer lag** | Are consumers keeping up? |
| Under-replicated partitions | Replication health (should be 0) |
| Offline partitions / active controller count | Cluster availability (controller count must be 1) |
| Request latency, produce/fetch rate | Performance |
| Disk usage, network I/O, page-cache hit rate | Capacity |
| ISR shrink/expand rate | Flapping brokers |

Tools: JMX → Prometheus (JMX exporter) → Grafana; Burrow / `kafka-lag-exporter` for lag; **Kafka UI / AKHQ / Redpanda Console** for browsing topics.

### 10.2 Security checklist
- **Encryption in transit:** TLS (`security.protocol=SSL` / `SASL_SSL`).
- **Authentication:** SASL (`SCRAM-SHA-512`, `PLAIN` over TLS, `OAUTHBEARER`, GSSAPI/Kerberos) or mutual TLS.
- **Authorization:** ACLs (per principal, topic, group, operation).
- Encrypt sensitive fields at the application layer if brokers/disks aren't trusted.

Python client config for SASL_SSL:

```python
conf = {
    "bootstrap.servers": "broker1:9093,broker2:9093",
    "security.protocol": "SASL_SSL",
    "sasl.mechanism": "SCRAM-SHA-512",
    "sasl.username": "my-app",
    "sasl.password": "••••••",              # load from a secret manager or env var, never hard-code
    "ssl.ca.location": "/etc/ssl/ca.pem",
}
```

### 10.3 Tuning cheat sheet

**Producer throughput:** raise `linger.ms` (10–100), raise `batch.size`, use `compression.type=lz4|zstd`.
**Producer latency:** `linger.ms=0`, fewer partitions touched per batch.
**Durability:** `acks=all` + idempotence + `min.insync.replicas=2`.
**Consumer throughput:** more partitions + more consumers; raise `fetch.min.bytes` / `max.partition.fetch.bytes`; process in batches; avoid slow work inside the poll loop (use a worker pool, but commit offsets only for completed work).
**Avoiding rebalance storms:** tune `max.poll.interval.ms`, use `cooperative-sticky`, use **static membership** (`group.instance.id`) so restarts don't trigger rebalances.

### 10.4 Python-specific advice
- `confluent-kafka` releases the GIL in the C library, but your **processing code** is still subject to it. For CPU-heavy work use multiprocessing (one consumer per process) or hand off to workers.
- Never block longer than `max.poll.interval.ms` without calling `poll()`.
- Use `consumer.pause()/resume()` for backpressure.
- Prefer one `Producer` instance per process (thread-safe, reuse it).

### 10.5 Cluster operations to be aware of
- **KRaft** quorum: 3 (or 5) controllers in production; combined broker+controller is OK for small setups.
- Rolling restarts: one broker at a time, wait for under-replicated partitions to return to 0.
- Rebalancing data across brokers: `kafka-reassign-partitions.sh` or Cruise Control.
- **Tiered storage** (offload old segments to object storage) is available in recent versions.
- **Multi-cluster / DR:** MirrorMaker 2, Confluent Cluster Linking.
- Managed options: Confluent Cloud, Amazon MSK, Aiven, Redpanda (Kafka-API compatible) — worth knowing before running your own.

**Exercise 10:** Benchmark your local setup using `kafka-producer-perf-test.sh` and `kafka-consumer-perf-test.sh`. Vary `linger.ms`, `batch.size`, and compression and record throughput changes.

```bash
./kafka-producer-perf-test.sh --topic perf --num-records 1000000 --record-size 200 \
  --throughput -1 --producer-props bootstrap.servers=localhost:9092 linger.ms=20 compression.type=lz4
```

---

## Module 11: Design Patterns

### 11.1 Event-driven microservices
Services publish **domain events** (`OrderPlaced`, `PaymentCaptured`) rather than calling each other synchronously. Each service owns its data and reacts to events.

### 11.2 Retry topics and Dead Letter Queue (DLQ)

```python
import json
from confluent_kafka import Consumer, Producer

c = Consumer({"bootstrap.servers": "localhost:9092", "group.id": "payments", "enable.auto.commit": False,
              "auto.offset.reset": "earliest"})
p = Producer({"bootstrap.servers": "localhost:9092"})
c.subscribe(["payments"])

MAX_RETRIES = 3

while True:
    m = c.poll(1.0)
    if m is None or m.error():
        continue
    headers = dict(m.headers() or [])
    attempts = int(headers.get("attempts", b"0"))
    try:
        handle(json.loads(m.value()))
    except Exception as e:
        if attempts + 1 >= MAX_RETRIES:
            p.produce("payments.dlq", key=m.key(), value=m.value(),
                      headers={"error": str(e).encode(), "attempts": str(attempts + 1).encode()})
        else:
            p.produce("payments.retry", key=m.key(), value=m.value(),
                      headers={"attempts": str(attempts + 1).encode()})
        p.flush()
    c.commit(message=m, asynchronous=False)
```

Use **delayed** retry topics (e.g. `retry-1m`, `retry-10m`) to avoid hammering a failing dependency. Always alert on DLQ growth.

### 11.3 Transactional outbox (solving the "dual write" problem)
Problem: "update DB **and** publish event" can't be atomic across two systems.
Solution: in **one DB transaction**, write the business row and an `outbox` row. A separate process (a poller, or **Debezium CDC**) publishes outbox rows to Kafka. Consumers are idempotent.

```sql
BEGIN;
  INSERT INTO orders(id, customer, amount) VALUES (...);
  INSERT INTO outbox(id, aggregate_id, type, payload) VALUES (..., 'OrderPlaced', '{...}');
COMMIT;
```

### 11.4 Event sourcing & CQRS
Store state changes as an immutable event log (Kafka as the log, or alongside a DB), and build **read models** by consuming it. Rebuilding a read model = replaying the topic from offset 0.

### 11.5 Change Data Capture (CDC)
Debezium → Kafka → sinks (search, cache, warehouse). Use compacted topics to keep the "latest row state per primary key."

### 11.6 Saga pattern
Coordinate multi-service workflows with events and **compensating actions** (e.g. `PaymentFailed` → `ReleaseInventory`) instead of distributed transactions.

### 11.7 Anti-patterns to avoid
- One giant topic for everything, or one topic per entity instance (millions of topics).
- Huge messages (default max ~1 MB; store blobs in object storage and send a pointer).
- Using Kafka as a request/response RPC system or as a general-purpose database (query by arbitrary field).
- Ignoring partition keys, then needing ordering later.
- Auto-commit plus non-idempotent processing.
- Changing schemas without a registry and compatibility rules.

---

## Module 12: Testing

### 12.1 Integration tests with Testcontainers

```bash
pip install testcontainers[kafka] pytest confluent-kafka
```

```python
# test_roundtrip.py
import json
from confluent_kafka import Producer, Consumer
from testcontainers.kafka import KafkaContainer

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
```

### 12.2 Unit-test tips
- Keep business logic in pure functions (`handle(event) -> result`) and test them without Kafka.
- Wrap the consumer/producer behind a thin interface and mock it for unit tests.
- Test the failure paths: poison messages, duplicate delivery, rebalance mid-processing, broker unavailable.

---

## Module 13: Capstone Projects

Build these in order of difficulty:

1. **Click-stream pipeline (beginner).** A Python script generates page-view events → topic `pageviews` (key = user_id) → consumer prints top pages per minute.
2. **Order processing system (intermediate).** Services: `order-api` (producer) → `inventory` and `billing` (separate consumer groups) → `notifications`. Add a retry topic and a DLQ, and make handlers idempotent.
3. **Real-time fraud flagging (intermediate+).** Stream of transactions; flag if one card has >3 transactions in 60 s using a windowed aggregation (Quix Streams or hand-rolled) → output topic `alerts`.
4. **CDC pipeline (advanced).** Postgres → Debezium → Kafka → sink to Elasticsearch/OpenSearch, with Avro + Schema Registry; demonstrate schema evolution.
5. **Exactly-once enrichment (advanced).** Transactional consume-transform-produce (Module 7) joining orders with a compacted `customers` topic (keep it in a dict, refreshed from the compacted topic).
6. **Observability (advanced).** Export Kafka + consumer-lag metrics to Prometheus/Grafana and alert on lag and under-replicated partitions.

---

## Module 14: Cheat Sheets & Resources

### CLI cheat sheet (`/opt/kafka/bin/`)

```bash
# Topics
kafka-topics.sh --bootstrap-server H:9092 --create --topic T --partitions 3 --replication-factor 1
kafka-topics.sh --bootstrap-server H:9092 --describe --topic T
kafka-topics.sh --bootstrap-server H:9092 --alter --topic T --partitions 6
kafka-topics.sh --bootstrap-server H:9092 --delete --topic T

# Configs
kafka-configs.sh --bootstrap-server H:9092 --entity-type topics --entity-name T --describe
kafka-configs.sh --bootstrap-server H:9092 --entity-type topics --entity-name T --alter --add-config retention.ms=86400000

# Groups
kafka-consumer-groups.sh --bootstrap-server H:9092 --list
kafka-consumer-groups.sh --bootstrap-server H:9092 --describe --group G
kafka-consumer-groups.sh --bootstrap-server H:9092 --group G --topic T --reset-offsets --to-earliest --execute

# Console clients
kafka-console-producer.sh --bootstrap-server H:9092 --topic T --property "parse.key=true" --property "key.separator=:"
kafka-console-consumer.sh --bootstrap-server H:9092 --topic T --from-beginning --property print.key=true --property print.partition=true
```

### Config quick reference

| Goal | Settings |
|---|---|
| Don't lose data | RF=3, `min.insync.replicas=2`, `acks=all`, `enable.idempotence=true` |
| Max throughput | `linger.ms=20+`, bigger `batch.size`, `compression.type=lz4/zstd` |
| Fewer rebalances | `cooperative-sticky`, static membership, sane `max.poll.interval.ms` |
| Exactly-once (Kafka→Kafka) | `transactional.id` + `read_committed` + `send_offsets_to_transaction` |
| Latest-value-per-key store | `cleanup.policy=compact` |

### Glossary
**Offset** position in a partition · **LSO / HW** last stable offset / high watermark (what consumers may read) · **ISR** in-sync replicas · **Tombstone** record with null value, used to delete a key in compacted topics · **Rebalance** reassigning partitions among group members · **SMT** single message transform · **CDC** change data capture · **DLQ** dead letter queue · **KRaft** Kafka's built-in Raft-based metadata quorum (replaces ZooKeeper).

### Recommended resources
- **Official docs:** https://kafka.apache.org/documentation/
- **confluent-kafka-python:** https://github.com/confluentinc/confluent-kafka-python (see the `examples/` folder)
- **librdkafka config reference** (all client configs): https://github.com/confluentinc/librdkafka/blob/master/CONFIGURATION.md
- **Confluent Developer** (free courses, tutorials): https://developer.confluent.io/
- **Book:** *Kafka: The Definitive Guide* (Shapira, Palino, Sivaram, Petty), the standard reference.
- **Book:** *Designing Event-Driven Systems* (Ben Stopford), free from Confluent.
- **Debezium docs:** https://debezium.io/documentation/
- **Quix Streams:** https://quix.io/docs/

### Suggested study schedule

| Week | Focus |
|---|---|
| 1 | Modules 1–3, then produce/consume from CLI and Python (Modules 4–5) |
| 2 | Consumer groups, offsets, lag, rebalancing; Module 6 reliability |
| 3 | Delivery semantics, transactions, schemas (Modules 7–8) |
| 4 | Connect + stream processing (Module 9), build capstone 1–2 |
| 5 | Ops, security, tuning (Module 10); patterns (Module 11) |
| 6 | Testing (Module 12); build capstone 4 or 5; read the *Definitive Guide* chapters you skipped |

---

*Tip: type the code yourself instead of copy-pasting, break things on purpose (kill consumers, stop brokers, send bad data), and watch what Kafka does. That's where the real understanding comes from.*
