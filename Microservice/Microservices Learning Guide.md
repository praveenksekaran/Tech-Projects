# Microservices Learning Guide
**Python (FastAPI) · AWS Serverless · Containers · MongoDB**

Written for someone who already knows architecture and delivery, wants to get hands-on again, and is preparing for engineering manager (or more senior) interviews. Facts about AWS limits were checked in December 2026; recheck them before an interview or a production design.

## Contents
1. [How to use this guide](#1-how-to-use-this-guide)
2. [Fundamentals](#2-fundamentals)
3. [Designing service boundaries](#3-designing-service-boundaries)
4. [Communication](#4-communication)
5. [Data](#5-data)
6. [Microservice patterns](#6-microservice-patterns)
7. [Choosing a database for microservices](#7-choosing-a-database-for-microservices)
8. [Two services, one database](#8-two-services-one-database)
9. [Resilience](#9-resilience)
10. [Security](#10-security)
11. [Observability](#11-observability)
12. [Testing](#12-testing)
13. [Containers](#13-containers)
14. [AWS serverless](#14-aws-serverless)
15. [Build it: the order and payment system](#15-build-it-the-order-and-payment-system)
16. [Delivery and operations](#16-delivery-and-operations)
17. [Leading microservices](#17-leading-microservices)
18. [Interview questions and answers](#18-interview-questions-and-answers)
19. [Cheat sheet](#19-cheat-sheet)

---

## 1. How to use this guide

| Week | Study | Do | You can now |
|---|---|---|---|
| 1 | Sections 2 to 8 | Draw boundaries for a domain you know | Justify a design |
| 2 | Sections 9 to 13 | Run the tests and the local containers | Explain failure handling |
| 3 | Sections 14 and 15 | Deploy to an AWS sandbox | Build and operate a service |
| 4 | Sections 16 to 19 | Answer the questions aloud, timed | Interview with confidence |

For every pattern, be able to say three things: **the problem it solves, what it costs, and when you would not use it.** That is what separates a senior answer from a textbook one.

---

## 2. Fundamentals

### 2.1 What a microservice is
A small service that owns **one business capability** and its **data**, and can be **deployed on its own**. Size in lines of code is not the test. Independent change is.

### 2.2 Monolith, modular monolith, microservices

| | Monolith | Modular monolith | Microservices |
|---|---|---|---|
| Deployment | One unit | One unit, strict modules | Many units |
| Data | Shared | Separated by module | Private to each service |
| Calls | In-process | In-process | Network |
| Transactions | ACID, easy | ACID, easy | Eventual consistency |
| Best when | Small team, new product | Growing product, unclear boundaries | Many teams, clear boundaries |

### 2.3 When *not* to use microservices
- One team, or a product still looking for market fit.
- Domain boundaries are not understood yet.
- No automated testing, deployment or monitoring.
- The real problem is messy code. Splitting it gives you a **distributed monolith**: services that must be released together.

**Example.** If adding a "gift message" field needs coordinated releases of Order, Payment and Notification, the boundaries are wrong.

### 2.4 The fallacies to remember
The network is not reliable, latency is not zero, bandwidth is not infinite, and the network is not secure. Sections 9 and 10 follow from these.

---

## 3. Designing service boundaries

### 3.1 Domain-driven design in five terms

| Term | Meaning | Shop example |
|---|---|---|
| Domain / subdomain | The business area and its parts | Retail: ordering, payments, shipping |
| Bounded context | Where a model and its words have one meaning | "Customer" differs in Billing and Support |
| Aggregate | Data that must change together | An order with its items |
| Domain event | A fact that already happened | `OrderPlaced` |
| Anti-corruption layer | Translator that keeps another model out | Adapter around a legacy ERP |

### 3.2 A method you can use in a workshop
1. **Event storming:** list business events on a timeline with domain experts.
2. Group events by the decisions and data around them.
3. Each group is a candidate bounded context.
4. Test each one: can one team own it? Can it deploy alone? Does it need synchronous calls to do its main job?
5. Start coarse. Splitting later is cheaper than merging.

### 3.3 Smells of bad boundaries
Chatty calls between two services, a shared database, shared domain libraries, and releases that must be ordered.

---

## 4. Communication

### 4.1 Synchronous or asynchronous

| Style | Options | Use when | Watch out for |
|---|---|---|---|
| Synchronous | REST, gRPC, GraphQL | The caller needs the answer now | Failures and latency add up along the chain |
| Asynchronous command | Queue (SQS) | Work one consumer must do | Duplicates, backlog |
| Asynchronous event | Pub/sub (SNS, EventBridge) | Many parties care about a fact | Harder to trace, schema changes |
| Stream | Kafka, Kinesis | Ordered, replayable, high volume | Partitioning and consumer lag |

**Availability maths.** Three services called in a chain, each 99.9% available, give about 0.999³ = 99.7% if failures are independent.

### 4.2 REST API design
- Nouns and plural paths: `POST /v1/orders`, `GET /v1/orders/{id}`.
- Meaningful status codes: 201 created, 202 accepted, 401, 404, 409 conflict, 422 invalid, 429 throttled, 503 unavailable.
- Idempotency key on `POST`, so a retry does not create a second order.
- Pagination on every list. A published OpenAPI contract (FastAPI generates it at `/docs`).

### 4.3 Versioning and compatibility
Add optional fields; never rename or repurpose one. Consumers ignore fields they do not know. For a breaking change, run `v1` and `v2` together, migrate consumers, then retire `v1` (**expand and contract**). Events carry a `version` field.

### 4.4 API gateway, BFF and service discovery
- **API gateway:** one entry point for routing, authentication and throttling. Keep business logic out.
- **Backend for frontend:** a separate API shaped for web or mobile.
- **Service discovery:** how a service finds another. Kubernetes and ECS provide it; with Lambda you address API URLs, queues and buses.
- **Service mesh:** proxies that add mTLS, retries and telemetry between containers. Worth it only at scale.

---

## 5. Data

### 5.1 Database per service
Each service alone reads and writes its data. Others ask through an API or listen to events. A separate database or schema with its own credentials is enough; a separate cluster is not required.

With **MongoDB**, the document maps well to an aggregate. An order and its items live in one document, and a single-document write is atomic.

```javascript
db.orders.createIndex({ customer_id: 1, created_at: -1 })
db.orders.createIndex({ "pending_events.event_id": 1 }, { sparse: true })
```

### 5.2 CAP and consistency
When a network partition happens, you choose between consistency and availability. Say it per operation: stock reservation may need consistency; a product view count does not. **Eventual consistency** must be visible in the product, for example an order shown as `PENDING`.

### 5.3 Saga: transactions across services
A saga is a series of local transactions, each with a **compensating action** if a later step fails.

| | Choreography | Orchestration |
|---|---|---|
| How | Services react to events | A coordinator calls each step |
| Good | Loose coupling, simple flows | Visible state, complex flows |
| Bad | Flow is hard to follow | Coordinator can grow too smart |
| AWS | EventBridge, SNS, SQS | Step Functions, Lambda durable functions |

```mermaid
sequenceDiagram
    participant C as Client
    participant O as Order service
    participant B as Event bus and queues
    participant P as Payment service
    C->>O: POST /v1/orders
    O->>O: Save order PENDING + outbox event
    O-->>C: 201 PENDING
    O->>B: OrderPlaced (relay)
    B->>P: OrderPlaced
    P->>P: Charge once
    P->>B: PaymentSucceeded or PaymentFailed
    B->>O: result
    O->>O: CONFIRMED or CANCELLED
```

Why not two-phase commit? It holds locks across services, and one slow participant stalls the rest.

### 5.4 Transactional outbox
**Problem (dual write):** saving to the database and publishing an event are two operations. A crash between them loses the event.

**Solution:** write the event into the same document as the business change. A relay publishes it afterwards and removes it. You get **at-least-once** delivery, so consumers must be idempotent. MongoDB change streams can replace polling when latency matters.

### 5.5 Idempotency
Running an operation twice has the same effect as once. Three techniques, all used in the lab:
1. A unique key on insert (`_id` derived from the idempotency key).
2. A conditional update (`where status = PENDING`).
3. Passing an idempotency key to the external provider.

### 5.6 CQRS and event sourcing

| Pattern | Idea | Use when | Cost |
|---|---|---|---|
| CQRS | Separate write model and read model | Reads differ greatly from writes, or join several services | Read model lags |
| Event sourcing | Store events; derive current state | Audit and history are core, such as ledgers | Schema evolution, rebuilds |
| API composition | One service calls several and merges | Simple cross-service queries | Latency, partial failure |

---

## 6. Microservice patterns

### 6.1 Pattern map

| Group | Pattern | Problem it solves | Cost |
|---|---|---|---|
| Decomposition | By business capability / subdomain | Where to cut | Needs domain knowledge |
| Decomposition | Strangler fig | Replacing a monolith safely | Two systems for a while |
| Integration | API gateway | One entry point | Can become a bottleneck |
| Integration | Backend for frontend | Different client needs | More code to own |
| Integration | API composition | Query across services | Latency, partial failure |
| Integration | Anti-corruption layer | Legacy model leaking in | Translation code |
| Data | Database per service | Independent change | No cross-service joins |
| Data | Saga | Cross-service transaction | Compensations, visible interim states |
| Data | Transactional outbox | Lost events | Relay, duplicates |
| Data | Inbox (idempotent consumer) | Duplicate messages | Store processed IDs |
| Data | CQRS | Heavy or complex reads | Stale read model |
| Data | Event sourcing | Full history | Harder queries and schema change |
| Reliability | Timeout, retry, circuit breaker, bulkhead | Cascading failure | Tuning (section 9) |
| Deployment | Sidecar | Add logging or mTLS without changing code | Extra resources |
| Deployment | Ambassador | Proxy for outbound calls | Extra hop |

### 6.2 Orchestrated saga, CQRS and API composition in code

**`patterns.py`**

```python
def run_saga(steps, ctx):
    """Orchestrated saga. steps = [(action, compensation), ...]"""
    done = []
    try:
        for action, compensate in steps:
            action(ctx)
            done.append(compensate)
    except Exception:
        for compensate in reversed(done):
            compensate(ctx)          # must be idempotent and retryable
        raise


def project(view, event):
    """CQRS read model: one document per customer, built from events."""
    view.update_one({"_id": event["customer_id"]},
                    {"$setOnInsert": {"orders": {}}}, upsert=True)
    view.update_one({"_id": event["customer_id"]},
                    {"$set": {f"orders.{event['order_id']}": event["status"]}})


def order_page(order_id, get_order, get_shipment):
    """API composition: the optional part may fail, the core may not."""
    page = {"order": get_order(order_id), "shipment": None}
    try:
        page["shipment"] = get_shipment(order_id)
    except (TimeoutError, ConnectionError):
        pass                          # degrade instead of failing the page
    return page
```

**`test_patterns.py`**

```python
import mongomock
import pytest

from patterns import order_page, project, run_saga


def test_saga_compensates_in_reverse():
    log = []

    def step(name):
        return lambda ctx: log.append(name)

    def fail(ctx):
        raise RuntimeError("shipping unavailable")

    with pytest.raises(RuntimeError):
        run_saga([(step("reserve"), step("release")),
                  (step("charge"), step("refund")),
                  (fail, step("cancel-shipment"))], {})
    assert log == ["reserve", "charge", "refund", "release"]


def test_projection_is_idempotent():
    view = mongomock.MongoClient().read.orders_by_customer
    event = {"customer_id": "c1", "order_id": "o1", "status": "CONFIRMED"}
    project(view, event)
    project(view, event)
    assert view.find_one()["orders"] == {"o1": "CONFIRMED"}


def test_composition_degrades():
    def down(_):
        raise TimeoutError

    page = order_page("o1", lambda i: {"id": i}, down)
    assert page == {"order": {"id": "o1"}, "shipment": None}
```

This orchestrator keeps its progress in memory, so a crash loses it. In production, persist each step with **Step Functions** or **Lambda durable functions**.

The projection ignores duplicates but not **out-of-order** events. Add a version number to the event and apply only newer ones.

### 6.3 Inbox pattern
Record the message ID in the same transaction as the business change:

```python
from pymongo.errors import DuplicateKeyError

def handle(client, db, message):
    def work(session):
        db.inbox.insert_one({"_id": message["event_id"]}, session=session)
        db.points.update_one({"_id": message["customer_id"]},
                             {"$inc": {"points": 10}}, session=session, upsert=True)
    try:
        with client.start_session() as session:
            session.with_transaction(work)
    except DuplicateKeyError:
        pass   # already processed
```

### 6.4 How to choose in an interview
Start from the problem: "We can lose events, so I would use an outbox." Naming a pattern without the problem sounds memorised.

---

## 7. Choosing a database for microservices

### 7.1 Options

| Type | Examples | Good for | Weak at |
|---|---|---|---|
| Document | MongoDB, Amazon DocumentDB | Aggregates such as orders, profiles, catalogue | Many-way joins |
| Key-value / wide item | DynamoDB | Known access patterns, very high scale, serverless | Ad hoc queries |
| Relational | Aurora or RDS (PostgreSQL, MySQL) | Ledgers, strong constraints, reporting joins | Horizontal write scaling |
| In-memory | ElastiCache (Valkey, Redis) | Cache, sessions, rate limits | Being the only copy of important data |
| Search | OpenSearch, Atlas Search | Text search and filtering | Source of truth |
| Graph | Neptune | Relationships: fraud, recommendations | General transactions |
| Wide column | Cassandra, Amazon Keyspaces | Very high write volume | Flexible queries |
| Analytics | Redshift, S3 with Athena | Reporting across services | Live transactions |

### 7.2 Questions to ask, in order
1. What are the access patterns (reads, writes, queries)?
2. What must change **atomically**?
3. How consistent must a read be?
4. What volume, latency and growth?
5. Who will operate it, and what does it cost?

### 7.3 Polyglot persistence for the shop

| Service | Choice | Reason |
|---|---|---|
| Order | MongoDB | An order is one document |
| Payment | Aurora PostgreSQL | Ledger, constraints, audit (the lab uses MongoDB to stay simple) |
| Catalogue search | OpenSearch | Text search, fed by events |
| Cart | DynamoDB with TTL | Simple key lookups, expiry |
| Reporting | S3 and Athena | Keeps analytics off live databases |

Every extra database type adds skills, backups and on-call load. Start with one and add another only for a clear need.

### 7.4 Transaction support

| Database | What you get |
|---|---|
| PostgreSQL / Aurora | Full ACID transactions within one database |
| MongoDB | Single-document atomicity; multi-document transactions on replica sets and sharded clusters, not standalone servers; one-minute default time limit |
| DynamoDB | `TransactWriteItems`: up to 100 actions and 4 MB, same account and Region |

None of these gives one transaction across two independently deployed services that each use their own connection.

---

## 8. Two services, one database

### 8.1 Why it happens and why it hurts
It happens during monolith migration, for reporting shortcuts, or to get joins and transactions back.

| Problem | Example |
|---|---|
| Schema coupling | Payment renames a field and Order breaks |
| Hidden writes | Two services change `status` with different rules |
| Lock and write conflicts | Both update the same wallet or stock document |
| Shared capacity | One service's heavy query slows the other |
| Release coupling | Migrations must be coordinated |

### 8.2 The key point about rollback
A transaction belongs to **one session on one connection**, not to a database. Sharing a database does **not** let Order roll back what Payment has committed.

```mermaid
sequenceDiagram
    participant O as Order service
    participant D as Shared database
    participant P as Payment service
    O->>D: insert order, COMMIT
    O->>P: take payment
    P->>D: begin, insert payment, debit wallet
    D-->>P: not enough balance
    P->>D: ABORT (payment writes only)
    P-->>O: declined
    O->>D: compensate: order = CANCELLED
```

### 8.3 Working example
Tested on a MongoDB 8 replica set.

**`shared_db/shop_tx.py`**

```python
"""Order and Payment code that shares one MongoDB database."""
from pymongo.errors import PyMongoError


class Declined(Exception):
    pass


def place_order(db, order_id, session=None):          # "Order" code
    db.orders.insert_one({"_id": order_id, "status": "PENDING"},
                         session=session)


def take_payment(db, order_id, amount, session=None): # "Payment" code
    db.payments.insert_one({"_id": order_id, "amount": amount},
                           session=session)
    done = db.wallets.update_one(
        {"_id": "cust-1", "balance": {"$gte": amount}},
        {"$inc": {"balance": -amount}}, session=session)
    if done.modified_count == 0:
        raise Declined("not enough balance")


def checkout_one_transaction(client, order_id, amount):
    """One process owns both writes, so the database can roll back both."""
    db = client.shop

    def work(session):   # may run more than once: database work only
        place_order(db, order_id, session)
        take_payment(db, order_id, amount, session)

    with client.start_session() as session:
        session.with_transaction(work)


def checkout_two_services(client, order_id, amount):
    """Each service commits separately, as two deployed services would."""
    db = client.shop
    place_order(db, order_id)                    # committed immediately
    try:
        with client.start_session() as session:
            session.with_transaction(
                lambda s: take_payment(db, order_id, amount, s))
    except (Declined, PyMongoError):
        cancel_order(db, order_id)               # compensation, not rollback
        raise


def cancel_order(db, order_id):
    # Conditional: never overwrite a state someone else has moved on from
    db.orders.update_one({"_id": order_id, "status": "PENDING"},
                         {"$set": {"status": "CANCELLED"}})
```

**`shared_db/test_shop_tx.py`**

```python
"""Run against a real replica set: mongomock has no transactions."""
import os

import pytest
from pymongo import MongoClient
from pymongo.errors import OperationFailure

from shop_tx import (Declined, checkout_one_transaction,
                     checkout_two_services, place_order, take_payment)

URI = os.getenv("MONGO_URI",
                "mongodb://127.0.0.1:27017/?directConnection=true")


@pytest.fixture
def client():
    client = MongoClient(URI)
    client.drop_database("shop")
    db = client.shop
    for name in ("orders", "payments", "wallets", "stock"):
        db.create_collection(name)
    db.wallets.insert_one({"_id": "cust-1", "balance": 100})
    db.stock.insert_one({"_id": "BOOK-1", "qty": 5})
    yield client
    client.close()


def test_no_transaction_leaves_half_done_work(client):
    db = client.shop
    place_order(db, "o1")
    with pytest.raises(Declined):
        take_payment(db, "o1", 500)
    assert db.orders.count_documents({}) == 1
    assert db.payments.count_documents({}) == 1    # money record, no money!


def test_one_transaction_rolls_back_everything(client):
    db = client.shop
    with pytest.raises(Declined):
        checkout_one_transaction(client, "o1", 500)
    assert db.orders.count_documents({}) == 0
    assert db.payments.count_documents({}) == 0
    assert db.wallets.find_one()["balance"] == 100


def test_other_service_commit_is_not_rolled_back(client):
    db = client.shop
    with pytest.raises(Declined):
        checkout_two_services(client, "o1", 500)
    assert db.payments.count_documents({}) == 0       # rolled back
    assert db.orders.find_one()["status"] == "CANCELLED"   # compensated


def test_two_transactions_on_one_document_conflict(client):
    db = client.shop
    one = {"$inc": {"qty": -1}}
    with client.start_session() as a, client.start_session() as b:
        a.start_transaction()
        b.start_transaction()
        db.stock.update_one({"_id": "BOOK-1"}, one, session=a)
        with pytest.raises(OperationFailure) as err:
            db.stock.update_one({"_id": "BOOK-1"}, one, session=b)
        assert err.value.has_error_label("TransientTransactionError")
        b.abort_transaction()
        a.commit_transaction()
    assert db.stock.find_one()["qty"] == 4


def test_read_then_write_loses_an_update(client):
    stock = client.shop.stock
    seen_by_orders = stock.find_one()["qty"]
    seen_by_returns = stock.find_one()["qty"]
    stock.update_one({}, {"$set": {"qty": seen_by_orders - 2}})
    stock.update_one({}, {"$set": {"qty": seen_by_returns + 1}})
    assert stock.find_one()["qty"] == 6            # the correct value is 4


def test_atomic_update_keeps_both(client):
    stock = client.shop.stock
    stock.update_one({"qty": {"$gte": 2}}, {"$inc": {"qty": -2}})
    stock.update_one({}, {"$inc": {"qty": 1}})
    assert stock.find_one()["qty"] == 4


def test_rollback_does_not_undo_outside_effects(client):
    db, emails = client.shop, []

    def work(session):
        place_order(db, "o1", session)
        emails.append("order confirmed")           # wrong place for this
        take_payment(db, "o1", 500, session)

    with client.start_session() as session, pytest.raises(Declined):
        session.with_transaction(work)
    assert db.orders.count_documents({}) == 0
    assert emails == ["order confirmed"]           # already sent
```

To run it, start MongoDB as a replica set, then run the tests. They **drop the `shop` database**, so use a throwaway server.

```bash
docker run -d --name mongo-tx -p 27017:27017 mongo:8 --replSet rs0
sleep 5
docker exec mongo-tx mongosh --quiet --eval \
  'rs.initiate({_id:"rs0",members:[{_id:0,host:"127.0.0.1:27017"}]})'
cd shared_db && python -m pytest test_shop_tx.py
```

### 8.4 What each test teaches

| Scenario | What happens | Fix |
|---|---|---|
| No transaction | Payment record exists but no money moved | Transaction |
| One owner, one transaction | Everything rolls back | Right choice if the data truly changes together |
| Two services | First commit stays | Saga with compensation |
| Same document, two transactions | One gets `TransientTransactionError` | Retry the whole transaction (`with_transaction` does) |
| Read, then write | An update is silently lost | Atomic operator, condition or version field |
| Email inside a transaction | Rollback cannot unsend it | Outbox: send only after commit |

### 8.5 Failure cases to raise in an interview
- **Crash between commit and compensation:** the order stays `PENDING`. Add a sweeper job that finds old pending orders and checks the payment status before acting.
- **Timeout with unknown result:** the payment may have succeeded. Query or retry with the same idempotency key; do not assume failure.
- **Unsafe compensation:** restoring an old snapshot overwrites newer changes. Apply a reverse operation with a condition.
- **Others can see interim states:** use a `PENDING` status as a lock that other actions respect.
- **Commit result unknown:** MongoDB labels it `UnknownTransactionCommitResult`; `with_transaction` retries the commit.

### 8.6 Getting out of a shared database
1. Give each collection or table **one owning service** that alone writes it.
2. Give each service its own credentials and remove the others' write rights.
3. Replace direct reads with an API or an event-fed copy.
4. Move to a separate database or schema.
5. Replace shared transactions with sagas.

**When to merge instead:** if two services always need one transaction, they are probably one service.

### 8.7 Interview questions

**Q. Two services share a database. Is that acceptable?**
As a transition, with one writer per table and a plan to separate. As a target design, no, because it removes independent change.

**Q. Payment fails after the order is saved. How do you roll back?**
I cannot roll back a committed transaction. I compensate by cancelling the order, make that idempotent and conditional, and reconcile stuck records.

**Q. Why not one distributed transaction (2PC) across services?**
It couples availability, holds locks while waiting, and many queues and SaaS providers cannot take part.

---

## 9. Resilience

| Pattern | Protects against | Rule of thumb |
|---|---|---|
| Timeout | Waiting forever | Every network call has one, shorter than the caller's |
| Retry + backoff + jitter | Brief faults | Only idempotent calls, few attempts, at one layer |
| Circuit breaker | Hammering a failing dependency | Fail fast, then probe |
| Bulkhead | One load using all capacity | Separate pools or concurrency limits |
| Rate limiting | Overload and abuse | Throttle at the gateway |
| Dead-letter queue | Poison messages | Alarm on it and have a replay runbook |
| Graceful degradation | Total failure | Show the order without recommendations |

**Retry storm:** 3 attempts at each of 3 layers can mean 27 calls to the bottom service.

### 9.1 Circuit breaker and retry in Python

**`resilience.py`**

```python
import random
import time


class CircuitOpen(Exception):
    pass


class CircuitBreaker:
    def __init__(self, threshold=3, reset_after=30.0, clock=time.monotonic):
        self.threshold, self.reset_after, self.clock = threshold, reset_after, clock
        self.failures, self.opened_at = 0, None

    def call(self, fn):
        if self.opened_at is not None:
            if self.clock() - self.opened_at < self.reset_after:
                raise CircuitOpen("failing fast")
            # otherwise "half-open": let this one trial call through
        try:
            result = fn()
        except Exception:
            self.failures += 1
            if self.opened_at is not None or self.failures >= self.threshold:
                self.opened_at = self.clock()
            raise
        self.failures, self.opened_at = 0, None
        return result


def retry(fn, attempts=3, base=0.2, sleep=time.sleep,
          retry_on=(TimeoutError, ConnectionError)):
    """Exponential backoff with jitter. Use only for idempotent calls."""
    for attempt in range(attempts):
        try:
            return fn()
        except retry_on:
            if attempt == attempts - 1:
                raise
            sleep(random.uniform(0, base * 2 ** attempt))
```

**`test_resilience.py`**

```python
import pytest

from resilience import CircuitBreaker, CircuitOpen, retry


def fail():
    raise TimeoutError


def test_breaker_opens_then_recovers():
    now = [0.0]
    breaker = CircuitBreaker(threshold=2, reset_after=10, clock=lambda: now[0])
    for _ in range(2):
        with pytest.raises(TimeoutError):
            breaker.call(fail)
    with pytest.raises(CircuitOpen):
        breaker.call(lambda: "ok")
    now[0] = 11
    assert breaker.call(lambda: "ok") == "ok"


def test_retry_gives_up():
    waits = []
    with pytest.raises(TimeoutError):
        retry(fail, sleep=waits.append)
    assert len(waits) == 2
```

In Lambda, this breaker's state lives in one execution environment and is not shared. Use it knowingly, or keep the state in a shared store.

---

## 10. Security

| Layer | Practice |
|---|---|
| User authentication | OAuth 2.0 / OpenID Connect (Cognito, Okta); validate JWT at the gateway |
| Authorisation | Check in each service that the caller owns the resource |
| Service to service | IAM roles and SigV4 on AWS, or mTLS |
| Secrets | Secrets Manager, never in code or images |
| Permissions | Least privilege, one IAM role per function |
| Input | Validate with Pydantic; never trust client prices or roles |
| Data | TLS in transit, encryption at rest, no personal data in logs |

The most common API flaw to mention is **broken object level authorisation**: user A reads user B's order by changing the ID. The lab code filters by `customer_id` to prevent it.

---

## 11. Observability

- **Logs:** structured JSON with a correlation ID passed through every call and event.
- **Metrics:** RED for services (rate, errors, duration); queue age and DLQ depth for async work.
- **Traces:** OpenTelemetry or AWS X-Ray to see the path across services.
- **SLI / SLO / error budget:** for example, 99.9% of order requests succeed in a month. That allows about 43 minutes of full outage in 30 days. When the budget is spent, reliability work comes before features.

Powertools for AWS Lambda adds structured logs, metrics and tracing with little code:

```python
# add aws-lambda-powertools to requirements.txt
from aws_lambda_powertools import Logger

logger = Logger(service="orders")

@logger.inject_lambda_context(correlation_id_path="requestContext.requestId")
def handler(event, context):
    logger.info("request received")
```

Alert on symptoms users feel (error rate, latency, oldest message age), not on every CPU spike.

---

## 12. Testing

| Level | Checks | How many |
|---|---|---|
| Unit | Business rules | Most |
| Integration | Real database and queue behaviour | Some |
| Contract | Producer and consumer agree (Pact, JSON Schema) | Every interface |
| End to end | Critical journeys | Very few |
| Resilience | Behaviour when a dependency fails | Regularly |

Contract tests let teams deploy independently. A large end-to-end suite takes that away.

---

## 13. Containers

### 13.1 Concepts

| Term | Meaning |
|---|---|
| Image | Immutable package: code, runtime, dependencies |
| Container | A running instance of an image |
| Registry | Image store, such as Amazon ECR |
| Orchestrator | Schedules, heals and scales containers (ECS, Kubernetes) |

A container shares the host kernel; a virtual machine brings its own, so containers are lighter and isolate less.

### 13.2 Dockerfile for the order service

**`orders/Dockerfile`**

```dockerfile
# Local/container image for the order API
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt uvicorn boto3
COPY *.py .
RUN useradd --create-home appuser
USER appuser
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

Points to explain: small base image, dependencies copied before code so the layer is cached, non-root user, a `.dockerignore`, one process per container, configuration through environment variables. In production also pin versions and scan images.

### 13.3 Run locally with Compose

**`compose.yaml`**

```yaml
services:
  mongo:
    image: mongo:8
    ports: ["27017:27017"]
    volumes: [mongo-data:/data/db]
  orders:
    build: ./orders
    ports: ["8000:8000"]
    environment:
      MONGO_URI: mongodb://mongo:27017
      LOCAL_DEV: "1"
    depends_on: [mongo]
volumes:
  mongo-data:
```

```bash
docker compose up --build
curl -X POST localhost:8000/v1/orders \
  -H "X-Customer-Id: cust-1" -H "Idempotency-Key: demo-key-001" \
  -H "Content-Type: application/json" \
  -d '{"items":[{"sku":"BOOK-1","qty":2}]}'
```

The order stays `PENDING` locally because no event bus is running. The tests exercise the rest of the flow. `LOCAL_DEV=1` enables the fake identity header and must never be set in AWS.

### 13.4 Containers on Lambda
Lambda also runs container images (up to 10 GB, against 250 MB unzipped for zip packages). The image must implement the Lambda runtime interface, so start from the AWS base image:

**`orders/Dockerfile.lambda`**

```dockerfile
FROM public.ecr.aws/lambda/python:3.13
COPY requirements.txt ${LAMBDA_TASK_ROOT}
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ${LAMBDA_TASK_ROOT}/
CMD ["app.handler"]
```

In SAM, set `PackageType: Image` for that function and remove `Runtime`, `Handler` and `CodeUri`; add `Metadata` with `Dockerfile: Dockerfile.lambda` and `DockerContext: orders/`.

### 13.5 Lambda, ECS or EKS?

| | Lambda | ECS on Fargate | EKS |
|---|---|---|---|
| You manage | Code | Task definitions | Kubernetes objects and upgrades |
| Scaling | Per request, to zero | By task | Pods and nodes |
| Limits | 15 minutes per invocation | Long running | Long running |
| Fits | Spiky, event-driven | Steady APIs, simple containers | Large platforms, Kubernetes skills |

**Kubernetes words interviewers use:** Pod (smallest unit), Deployment (replicas and rollout), Service (stable address), Ingress (outside traffic), ConfigMap and Secret, liveness and readiness probes, Horizontal Pod Autoscaler.

---

## 14. AWS serverless

### 14.1 Building blocks

| Need | Service |
|---|---|
| HTTP entry | API Gateway (HTTP or REST API) |
| Compute | Lambda |
| Queue | SQS |
| Fan-out | SNS |
| Event routing by content | EventBridge |
| Workflow | Step Functions, Lambda durable functions |
| Identity | Cognito, IAM |
| Data | MongoDB Atlas, or DynamoDB (AWS native) |
| Observe | CloudWatch, X-Ray |
| Deploy | SAM, CDK, Terraform |

### 14.2 Lambda essentials
- **Limits:** 900 seconds maximum; 128 MB to 10,240 MB memory (CPU scales with it); 6 MB synchronous request and response payload.
- **Cold start:** a new environment must load your code. Reduce it with small packages, clients created once and reused, provisioned concurrency, or SnapStart (Python 3.12+).
- **Concurrency:** one environment handles one request at a time in standard Lambda. Reserved concurrency caps a function and protects the database.
- **Stateless:** keep state outside. Reusing connections is an optimisation, not a guarantee.
- **Durable functions:** checkpointed multi-step code that can wait up to a year; an alternative to Step Functions for Python teams.

### 14.3 API Gateway: HTTP or REST API?
Choose **HTTP API** for cheaper, simpler APIs with built-in JWT authorisation. Choose **REST API** when you need API keys, per-client throttling, request validation, AWS WAF or private endpoints. An HTTP API integration times out at 30 seconds, so long work should return `202` and continue asynchronously.

### 14.4 SQS rules you must know
- Standard queues deliver at least once and do not guarantee order. FIFO queues order within a message group.
- Set the visibility timeout to at least six times the function timeout.
- Report partial batch failures, or one bad message makes the whole batch return.
- Always configure a dead-letter queue.

### 14.5 MongoDB from Lambda
Create the client once and reuse it, keep the pool small, and cap concurrency, because many environments can exhaust database connections. For private networking, place functions in a VPC and use AWS PrivateLink to Atlas; then check the route from the VPC to EventBridge and Secrets Manager (NAT gateway or VPC endpoints).

**DynamoDB instead?** It removes connection management and offers streams for the outbox, but you must design around access patterns up front.

---

## 15. Build it: the order and payment system

### 15.1 What you are building

```mermaid
flowchart LR
  U[Client] --> G[API Gateway + JWT] --> A[Order API Lambda]
  A --> M[(orders_db)]
  R[Relay Lambda, every minute] --> M
  R --> E{{EventBridge}}
  E --> Q1[SQS] --> P[Payment Lambda] --> N[(payments_db)]
  P --> E
  E --> Q2[SQS] --> C[Order result Lambda] --> M
```

### 15.2 Project layout

```text
shop/
├── template.yaml        compose.yaml
├── resilience.py        test_resilience.py
├── patterns.py          test_patterns.py
├── shared_db/           shop_tx.py  test_shop_tx.py
├── orders/
│   ├── app.py  relay.py  consumer.py  infra.py
│   ├── requirements.txt  Dockerfile  Dockerfile.lambda  .dockerignore
│   └── tests/test_orders.py
└── payments/
    ├── consumer.py  infra.py  requirements.txt
    └── tests/test_payments.py
```

The two services share no code. The small duplication in `infra.py` is deliberate, so each can change alone. One repository and one stack keep the lab simple; in production give each service its own pipeline and stack, and its own database user and secret.

### 15.3 Order service

**`orders/requirements.txt`**

```text
fastapi
mangum
pymongo
pydantic
```

**`orders/infra.py`**

```python
"""Connections are created once per execution environment and then reused."""
import json
import os
from functools import lru_cache

import boto3
from pymongo import MongoClient


def mongo_uri() -> str:
    secret_id = os.getenv("MONGO_SECRET_ID")
    if not secret_id:                      # local development
        return os.getenv("MONGO_URI", "mongodb://localhost:27017")
    secret = boto3.client("secretsmanager").get_secret_value(SecretId=secret_id)
    return json.loads(secret["SecretString"])["uri"]


@lru_cache
def get_db():
    client = MongoClient(mongo_uri(), maxPoolSize=5,
                         serverSelectionTimeoutMS=3000)
    return client["orders_db"]             # this service's private database


@lru_cache
def events_client():
    return boto3.client("events")


def publish(event: dict) -> None:
    result = events_client().put_events(Entries=[{
        "EventBusName": os.environ["EVENT_BUS"],
        "Source": "shop.orders",
        "DetailType": event["type"],
        "Detail": json.dumps(event),
    }])
    if result["FailedEntryCount"]:         # put_events does not raise for this
        raise RuntimeError(f"publish failed: {result['Entries']}")
```

**`orders/app.py`**

```python
import os
import uuid
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from mangum import Mangum
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from infra import get_db

app = FastAPI(title="Order Service", version="1.0.0")

# Stand-in for a catalogue service. Never trust a price sent by the client.
PRICES_PAISE = {"BOOK-1": 49900, "PEN-1": 2500}


class Item(BaseModel):
    sku: str
    qty: int = Field(gt=0, le=100)


class CreateOrder(BaseModel):
    items: list[Item] = Field(min_length=1, max_length=50)


def current_customer(request: Request,
                     x_customer_id: str | None = Header(None)) -> str:
    event = request.scope.get("aws.event")
    if event:   # API Gateway has already verified the JWT
        return event["requestContext"]["authorizer"]["jwt"]["claims"]["sub"]
    if os.getenv("LOCAL_DEV") == "1" and x_customer_id:
        return x_customer_id
    raise HTTPException(401, "Unauthenticated")


def view(order: dict) -> dict:
    return {"order_id": order["_id"], "status": order["status"],
            "total_paise": order["total_paise"]}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/v1/orders", status_code=201)
def create_order(body: CreateOrder,
                 idempotency_key: str = Header(min_length=8),
                 customer: str = Depends(current_customer),
                 db=Depends(get_db)):
    unknown = [i.sku for i in body.items if i.sku not in PRICES_PAISE]
    if unknown:
        raise HTTPException(422, f"Unknown SKU: {unknown}")

    order_id = str(uuid.uuid5(uuid.NAMESPACE_URL,
                              f"{customer}/{idempotency_key}"))
    items = [i.model_dump() for i in body.items]
    total = sum(PRICES_PAISE[i.sku] * i.qty for i in body.items)
    order = {
        "_id": order_id,
        "customer_id": customer,
        "items": items,
        "total_paise": total,
        "status": "PENDING",
        "created_at": datetime.now(timezone.utc),
        # Outbox: saved in the SAME document write, so both succeed or neither
        "pending_events": [{
            "event_id": str(uuid.uuid4()), "type": "OrderPlaced",
            "version": 1, "order_id": order_id, "total_paise": total,
        }],
    }
    try:
        db.orders.insert_one(order)
    except DuplicateKeyError:          # the client retried the same request
        existing = db.orders.find_one({"_id": order_id})
        if existing["items"] != items:
            raise HTTPException(409, "Idempotency-Key reused with new body")
        return view(existing)
    return view(order)


@app.get("/v1/orders/{order_id}")
def get_order(order_id: str,
              customer: str = Depends(current_customer),
              db=Depends(get_db)):
    # Filter by owner too, so nobody can read another customer's order
    order = db.orders.find_one({"_id": order_id, "customer_id": customer})
    if not order:
        raise HTTPException(404, "Order not found")
    return view(order)


handler = Mangum(app, lifespan="off")    # Lambda entry point
```

`Mangum` translates the API Gateway event into the request FastAPI expects, so the same app runs under Uvicorn and Lambda.

**`orders/relay.py`**

```python
"""Outbox relay: runs on a schedule and publishes events not yet sent."""
from infra import get_db, publish


def relay(db, send, limit: int = 100) -> int:
    sent = 0
    query = {"pending_events.event_id": {"$exists": True}}
    for order in db.orders.find(query).limit(limit):
        for event in order["pending_events"]:
            send(event)   # a crash after this line means a duplicate, not a loss
            db.orders.update_one(
                {"_id": order["_id"]},
                {"$pull": {"pending_events": {"event_id": event["event_id"]}}},
            )
            sent += 1
    return sent


def handler(event, context):
    return {"published": relay(get_db(), publish)}
```

**`orders/consumer.py`**

```python
"""Finishes the saga: reacts to payment results."""
import json
import logging

from infra import get_db

log = logging.getLogger()
NEW_STATUS = {"PaymentSucceeded": "CONFIRMED", "PaymentFailed": "CANCELLED"}


def apply_payment_result(db, detail: dict) -> None:
    # Only a PENDING order can change, so a duplicate event does nothing
    db.orders.update_one(
        {"_id": detail["order_id"], "status": "PENDING"},
        {"$set": {"status": NEW_STATUS[detail["type"]]}},
    )


def handler(event, context):
    failures = []
    for record in event["Records"]:
        try:
            apply_payment_result(get_db(), json.loads(record["body"])["detail"])
        except Exception:
            log.exception("failed message %s", record["messageId"])
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}   # only these are retried
```

### 15.4 Payment service

**`payments/requirements.txt`**

```text
pymongo
```

`payments/infra.py` is a copy of `orders/infra.py` with two changes: the database is `payments_db` and the event source is `shop.payments`.

**`payments/consumer.py`**

```python
"""Consumes OrderPlaced, charges once, publishes the result."""
import json
import logging
import uuid

from infra import get_db, publish

log = logging.getLogger()


def charge(order_id: str, amount_paise: int) -> bool:
    """Fake gateway. A real one must receive order_id as its idempotency key."""
    return amount_paise <= 500_000


def process(db, order: dict, send, gateway=charge) -> None:
    order_id = order["order_id"]
    payment = db.payments.find_one({"_id": order_id})
    if payment is None:
        ok = gateway(order_id, order["total_paise"])
        db.payments.update_one(
            {"_id": order_id},
            {"$setOnInsert": {"succeeded": ok, "amount": order["total_paise"]}},
            upsert=True,
        )
        payment = db.payments.find_one({"_id": order_id})

    # Always publish the stored result: a retry may follow a failed publish
    send({
        "event_id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"pay/{order_id}")),
        "type": "PaymentSucceeded" if payment["succeeded"] else "PaymentFailed",
        "version": 1,
        "order_id": order_id,
    })


def handler(event, context):
    failures = []
    for record in event["Records"]:
        try:
            process(get_db(), json.loads(record["body"])["detail"], publish)
        except Exception:
            log.exception("failed message %s", record["messageId"])
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}
```

### 15.5 Tests

**`orders/tests/test_orders.py`**

```python
import json

import mongomock
import pytest
from fastapi.testclient import TestClient

import consumer
from app import app
from infra import get_db
from relay import relay

HEADERS = {"X-Customer-Id": "cust-1", "Idempotency-Key": "key-12345678"}
BODY = {"items": [{"sku": "BOOK-1", "qty": 2}]}


@pytest.fixture
def db():
    return mongomock.MongoClient()["orders_db"]


@pytest.fixture
def client(db, monkeypatch):
    monkeypatch.setenv("LOCAL_DEV", "1")
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_retry_creates_one_order(client, db):
    first = client.post("/v1/orders", json=BODY, headers=HEADERS)
    again = client.post("/v1/orders", json=BODY, headers=HEADERS)
    assert first.status_code == 201
    assert first.json() == again.json()
    assert first.json()["total_paise"] == 99800
    assert db.orders.count_documents({}) == 1


def test_same_key_new_body_is_rejected(client):
    client.post("/v1/orders", json=BODY, headers=HEADERS)
    other = {"items": [{"sku": "PEN-1", "qty": 1}]}
    assert client.post("/v1/orders", json=other,
                       headers=HEADERS).status_code == 409


def test_other_customer_cannot_read(client):
    oid = client.post("/v1/orders", json=BODY,
                      headers=HEADERS).json()["order_id"]
    res = client.get(f"/v1/orders/{oid}", headers={"X-Customer-Id": "cust-2"})
    assert res.status_code == 404


def test_outbox_then_confirmation(client, db):
    oid = client.post("/v1/orders", json=BODY,
                      headers=HEADERS).json()["order_id"]
    sent = []
    assert relay(db, sent.append) == 1
    assert relay(db, sent.append) == 0
    assert sent[0]["type"] == "OrderPlaced"

    result = {"type": "PaymentSucceeded", "order_id": oid}
    consumer.apply_payment_result(db, result)
    consumer.apply_payment_result(db, {**result, "type": "PaymentFailed"})
    assert db.orders.find_one({"_id": oid})["status"] == "CONFIRMED"


def test_bad_message_is_reported_alone(db, monkeypatch):
    monkeypatch.setattr(consumer, "get_db", lambda: db)
    good = json.dumps({"detail": {"type": "PaymentFailed", "order_id": "x"}})
    out = consumer.handler({"Records": [
        {"messageId": "1", "body": good},
        {"messageId": "2", "body": "not json"}]}, None)
    assert out == {"batchItemFailures": [{"itemIdentifier": "2"}]}
```

**`payments/tests/test_payments.py`**

```python
import mongomock

from consumer import process


def test_duplicate_delivery_charges_once():
    db = mongomock.MongoClient()["payments_db"]
    calls, sent = [], []

    def gateway(order_id, amount):
        calls.append(order_id)
        return True

    order = {"order_id": "o-1", "total_paise": 99800}
    process(db, order, sent.append, gateway)
    process(db, order, sent.append, gateway)

    assert calls == ["o-1"]
    assert [e["type"] for e in sent] == ["PaymentSucceeded"] * 2
    assert sent[0]["event_id"] == sent[1]["event_id"]
```

```bash
python -m venv .venv && source .venv/bin/activate
pip install fastapi mangum pydantic pymongo boto3 mongomock pytest httpx
(cd orders && python -m pytest tests -o pythonpath=. --rootdir=.)
(cd payments && python -m pytest tests -o pythonpath=. --rootdir=.)
python -m pytest test_resilience.py
```

`mongomock` imitates MongoDB in memory, so these run without a server. The transaction examples in section 8 need a real replica set.

### 15.6 Infrastructure (AWS SAM)

**`template.yaml`**

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31

Parameters:
  MongoSecretArn: { Type: String }   # secret value: {"uri": "mongodb+srv://..."}
  JwtIssuer:      { Type: String }   # e.g. your Cognito user pool URL
  JwtAudience:    { Type: String }   # app client ID

Globals:
  Function:
    Runtime: python3.13
    Architectures: [arm64]
    MemorySize: 512
    Timeout: 10
    Tracing: Active
    Environment:
      Variables:
        MONGO_SECRET_ID: !Ref MongoSecretArn
        EVENT_BUS: !Ref Bus

Resources:
  Bus:
    Type: AWS::Events::EventBus
    Properties: { Name: !Sub "${AWS::StackName}-bus" }

  Api:
    Type: AWS::Serverless::HttpApi
    Properties:
      Auth:
        DefaultAuthorizer: Jwt
        Authorizers:
          Jwt:
            IdentitySource: "$request.header.Authorization"
            JwtConfiguration:
              issuer: !Ref JwtIssuer
              audience: [!Ref JwtAudience]

  OrderApiFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: orders/
      Handler: app.handler
      Policies:
        - AWSSecretsManagerGetSecretValuePolicy: { SecretArn: !Ref MongoSecretArn }
      Events:
        Create:
          Type: HttpApi
          Properties: { ApiId: !Ref Api, Path: /v1/orders, Method: POST }
        Read:
          Type: HttpApi
          Properties: { ApiId: !Ref Api, Path: "/v1/orders/{order_id}", Method: GET }

  RelayFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: orders/
      Handler: relay.handler
      Timeout: 50
      Policies:
        - AWSSecretsManagerGetSecretValuePolicy: { SecretArn: !Ref MongoSecretArn }
        - EventBridgePutEventsPolicy: { EventBusName: !Ref Bus }
      Events:
        EveryMinute:
          Type: Schedule
          Properties: { Schedule: rate(1 minute) }

  # ---------- Payment service: queue, DLQ, rule, function ----------
  PaymentDLQ:
    Type: AWS::SQS::Queue
    Properties: { MessageRetentionPeriod: 1209600 }
  PaymentQueue:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 60          # at least 6x the function timeout
      RedrivePolicy:
        deadLetterTargetArn: !GetAtt PaymentDLQ.Arn
        maxReceiveCount: 5
  OrderPlacedRule:
    Type: AWS::Events::Rule
    Properties:
      EventBusName: !Ref Bus
      EventPattern: { source: [shop.orders], detail-type: [OrderPlaced] }
      Targets: [{ Id: payments, Arn: !GetAtt PaymentQueue.Arn }]
  PaymentQueuePolicy:
    Type: AWS::SQS::QueuePolicy
    Properties:
      Queues: [!Ref PaymentQueue]
      PolicyDocument:
        Statement:
          - Effect: Allow
            Principal: { Service: events.amazonaws.com }
            Action: sqs:SendMessage
            Resource: !GetAtt PaymentQueue.Arn
            Condition: { ArnEquals: { "aws:SourceArn": !GetAtt OrderPlacedRule.Arn } }
  PaymentFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: payments/
      Handler: consumer.handler
      Policies:
        - AWSSecretsManagerGetSecretValuePolicy: { SecretArn: !Ref MongoSecretArn }
        - EventBridgePutEventsPolicy: { EventBusName: !Ref Bus }
      Events:
        Queue:
          Type: SQS
          Properties:
            Queue: !GetAtt PaymentQueue.Arn
            BatchSize: 10
            FunctionResponseTypes: [ReportBatchItemFailures]
            ScalingConfig: { MaximumConcurrency: 10 }  # protects the database

  # ---------- Order service: consumes payment results ----------
  ResultDLQ:
    Type: AWS::SQS::Queue
    Properties: { MessageRetentionPeriod: 1209600 }
  ResultQueue:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 60
      RedrivePolicy:
        deadLetterTargetArn: !GetAtt ResultDLQ.Arn
        maxReceiveCount: 5
  PaymentResultRule:
    Type: AWS::Events::Rule
    Properties:
      EventBusName: !Ref Bus
      EventPattern:
        source: [shop.payments]
        detail-type: [PaymentSucceeded, PaymentFailed]
      Targets: [{ Id: orders, Arn: !GetAtt ResultQueue.Arn }]
  ResultQueuePolicy:
    Type: AWS::SQS::QueuePolicy
    Properties:
      Queues: [!Ref ResultQueue]
      PolicyDocument:
        Statement:
          - Effect: Allow
            Principal: { Service: events.amazonaws.com }
            Action: sqs:SendMessage
            Resource: !GetAtt ResultQueue.Arn
            Condition: { ArnEquals: { "aws:SourceArn": !GetAtt PaymentResultRule.Arn } }
  OrderResultFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: orders/
      Handler: consumer.handler
      Policies:
        - AWSSecretsManagerGetSecretValuePolicy: { SecretArn: !Ref MongoSecretArn }
      Events:
        Queue:
          Type: SQS
          Properties:
            Queue: !GetAtt ResultQueue.Arn
            FunctionResponseTypes: [ReportBatchItemFailures]
            ScalingConfig: { MaximumConcurrency: 10 }

Outputs:
  ApiUrl:
    Value: !Sub "https://${Api}.execute-api.${AWS::Region}.amazonaws.com"
```

### 15.7 Deploy

You need an AWS sandbox account, the AWS CLI and SAM CLI, Docker, a MongoDB Atlas cluster, and a JWT issuer such as a Cognito user pool.

```bash
aws secretsmanager create-secret --name shop/mongo \
  --secret-string file://mongo-secret.json   # {"uri": "..."}; do not commit it
sam build --use-container      # builds dependencies for the Lambda platform
sam deploy --guided            # asks for the secret ARN, issuer and audience
sam logs --stack-name <stack> --tail
sam delete                     # clean up to avoid charges
```

In Atlas, create the indexes from section 5.1 and allow network access only from where your functions connect.

Call the API with `Authorization: Bearer <token>` and an `Idempotency-Key`. Within about a minute the order should change to `CONFIRMED`. An order above 500,000 paise is `CANCELLED` by the fake gateway.

### 15.8 Exercises
1. Order 11 books and follow the compensation path in the logs.
2. Force the payment function to raise, and watch the message reach the DLQ.
3. Add a Notification service without changing Order or Payment.
4. Add an optional `gift_message` field without breaking consumers.
5. Replace the choreography with a Step Functions workflow and compare.

---

## 16. Delivery and operations

### 16.1 Pipeline
Commit → unit and contract tests → security and dependency scan → build once → deploy to test → integration tests → progressive production release → automatic rollback on alarms.

### 16.2 Release strategies

| Strategy | How | Note |
|---|---|---|
| Rolling | Replace instances gradually | Two versions run together |
| Blue/green | Switch between two environments | Fast rollback, more cost |
| Canary | Small share of traffic first | Lambda aliases with CodeDeploy |
| Feature flag | Release separately from deploy | Remove old flags |

### 16.3 Migrating a monolith: strangler fig
1. Put a gateway in front of the monolith.
2. Pick a slice with clear boundaries and real business value.
3. Build it as a service; use an anti-corruption layer.
4. Move its data: change data capture or dual-run, then cut over.
5. Route traffic gradually, delete the old code, repeat.

### 16.4 Production readiness checklist
- [ ] Named owning team and on-call rota
- [ ] SLOs, dashboards, alarms and runbooks
- [ ] Timeouts, retries, idempotency, DLQ and replay
- [ ] Authentication, authorisation, secrets, least privilege
- [ ] Contract tests and a tested rollback
- [ ] Load test, concurrency limits, cost estimate
- [ ] Backup and restore actually tried

---

## 17. Leading microservices

### 17.1 Teams
**Conway's law:** system design tends to mirror how teams communicate. Shape teams around business capabilities.

| Team Topologies type | Role |
|---|---|
| Stream-aligned | Owns a flow of business value end to end |
| Platform | Provides paved roads: pipelines, templates, observability |
| Enabling | Helps others learn a capability |
| Complicated subsystem | Owns a specialist area |

### 17.2 Governance without a bottleneck
Standardise what crosses boundaries (API style, events, security, telemetry). Leave internals to teams. Record decisions as short **Architecture Decision Records**: context, options, decision, consequences.

### 17.3 Measuring success
DORA delivery metrics (deployment frequency, lead time for changes, change fail rate, failed deployment recovery time, rework rate), SLO attainment, cost per transaction and team health. Number of services is not a success measure.

### 17.4 Cost
Serverless is cheap when idle or spiky; steady heavy load can be cheaper on containers. Count NAT gateways, logs, data transfer, the database and engineering time, not only Lambda.

---

## 18. Interview questions and answers

Answer in this shape: **position, reason, trade-off, example.**

### 18.1 Concepts

**Q1. What are microservices, and what do they buy you?**
Independently deployable services, each owning a capability and its data. They buy team autonomy and selective scaling, and cost distributed-system complexity.

**Q2. When would you refuse to use them?**
Small team, unclear domain, weak automation. I would start with a modular monolith and extract when a boundary proves itself.

**Q3. How do you decide service size?**
By business boundary and team ownership, checked against independent deployability. Not by lines of code.

**Q4. What is a distributed monolith? How would you fix it?**
Services that must change and release together. Find the coupling (shared database, synchronous chains, shared models), then merge services or redraw boundaries.

### 18.2 Data and consistency

**Q5. How do you handle a transaction across services?**
A saga with compensations. Choreography for short flows, orchestration where state and visibility matter.

**Q6. A compensation fails. What then?**
Retry with backoff, then park it in a DLQ, alert, and reconcile. Money flows also need a scheduled reconciliation job.

**Q7. How do you publish an event reliably?**
Transactional outbox. It gives at-least-once delivery, so consumers are idempotent.

**Q8. Is exactly-once delivery possible?**
Do not design on it end to end. Aim for exactly-once *effect*: at-least-once delivery plus idempotency.

**Q9. How do you report across services?**
Publish events into a read model or data warehouse. Do not query other services' databases.

### 18.3 Reliability and operations

**Q10. One slow service is taking down the system. What do you do?**
Now: contain it with a timeout, circuit breaker or load shedding, and roll back a recent change. Later: remove the synchronous dependency, add bulkheads and capacity alarms.

**Q11. How do you debug a request across ten services?**
Correlation ID, distributed tracing and structured logs, starting from the SLO alert.

**Q12. How do you deploy without downtime?**
Backward-compatible changes, expand and contract for schemas, canary release, automatic rollback.

**Q13. Messages are piling up. Walk me through it.**
Check oldest message age, consumer errors and throttles, and downstream latency. Scale consumers only if the database can take it. Isolate poison messages.

### 18.4 AWS and containers

**Q14. SQS, SNS or EventBridge?**
SQS for work one consumer processes; SNS for high-volume fan-out; EventBridge for content-based routing between domains. I often route to a queue so each consumer has its own buffer and DLQ.

**Q15. How do you handle cold starts?**
Measure first. Then trim packages, reuse clients, and use SnapStart or provisioned concurrency where latency justifies the cost.

**Q16. Lambda or containers?**
Decide on traffic shape, run time, latency needs, team skills and cost. Mixed estates are normal.

**Q17. Image or container?**
An image is the immutable template; a container is a running instance.

**Q18. What protects your database during a traffic spike with Lambda?**
A queue to absorb writes, concurrency limits, small connection pools and throttling at the gateway.

### 18.5 System design: an order platform (45 minutes)

| Minutes | Cover |
|---|---|
| 0–8 | Requirements: users, peak rate, latency, availability, compliance, regions |
| 8–15 | Capabilities and boundaries |
| 15–25 | APIs, events, data ownership |
| 25–35 | Failure: duplicates, payment down, stock conflicts |
| 35–45 | Security, observability, cost, rollout, team ownership |

Say your assumptions aloud. For international users, raise data residency, latency by region and time zones for on-call.

### 18.6 Engineering manager questions

**Q19. Your team wants to move to microservices. How do you decide?**
Name the pain (release queue, scaling, ownership), measure it, check readiness, try one extraction with success criteria, then review.

**Q20. How do you get funding for the migration?**
Tie it to business outcomes such as lead time and incident cost. Deliver in slices with value at each step, not a multi-year rewrite.

**Q21. Two teams disagree about who owns a capability.**
Look at which team changes it most and owns the data and rules. Decide, record it in an ADR, and set a review date.

**Q22. How do you stop technology sprawl?**
A supported default stack and templates. Exceptions are allowed with a written case and ownership of the running cost.

**Q23. How do you handle a major incident?**
Clear incident commander, restore service first, keep stakeholders informed at set intervals, then a blameless review with tracked actions.

**Q24. How have you scaled a team, and what did it change in your architecture?**
Prepare a STAR story (situation, task, action, result) with numbers. Your growth of a team from 4 to 32 direct reports fits here: explain how you split ownership, what broke, and what you changed.

**Q25. Tell me about a technical decision you got wrong.**
Choose a real one. Show the signal you missed, how you corrected it and what you do differently now.

---

## 19. Cheat sheet

| If you hear | Think |
|---|---|
| Cross-service transaction | Saga + compensation |
| Lost events | Transactional outbox |
| Duplicates | Idempotency key, conditional write |
| Cascading failure | Timeout, circuit breaker, bulkhead |
| Poison message | DLQ + replay |
| Legacy migration | Strangler fig + anti-corruption layer |
| Cross-service query | API composition or CQRS |
| Breaking change | Version, expand and contract |
| Team coupling | Bounded contexts, Conway's law |

### Further reading
- *Building Microservices*, Sam Newman
- *Microservices Patterns*, Chris Richardson (and microservices.io)
- *Learning Domain-Driven Design*, Vlad Khononov
- *Team Topologies*, Matthew Skelton and Manuel Pais
- AWS Well-Architected Framework, Serverless Applications Lens
