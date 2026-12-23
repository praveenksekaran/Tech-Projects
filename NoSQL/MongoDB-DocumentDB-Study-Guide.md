# NoSQL Mastery: MongoDB, Amazon DocumentDB and Python

A hands-on study guide: learn the concepts, run the code, administer a cluster from the CLI, and build an application on top of it.

**Format:** 6-week plan, about 8 to 10 hours per week. Every section ends with a lab and a checkpoint.
**Stack:** Python 3.11+, PyMongo, `mongosh`, MongoDB (local Docker) and Amazon DocumentDB (AWS).

> **Version note.** DocumentDB is an AWS-built engine that emulates the MongoDB API. It is *not* MongoDB. According to the AWS docs, DocumentDB 8.0 adds MongoDB 8.0 driver support and also supports apps built on the 6.0 and 7.0 APIs, and 8.0 requires TLS 1.2 or higher. Always check the current list at <https://docs.aws.amazon.com/documentdb/latest/devguide/mongo-apis.html> before you rely on a feature. Learn on local MongoDB first, then verify every lab on DocumentDB.

---

## Table of contents

0. [Roadmap and how to use this guide](#0-roadmap)
1. [NoSQL fundamentals](#1-nosql-fundamentals)
2. [Lab environment setup](#2-lab-environment-setup)
3. [CRUD with mongosh](#3-crud-with-mongosh)
4. [Data modeling](#4-data-modeling)
5. [Indexing and query performance](#5-indexing-and-query-performance)
6. [Aggregation framework](#6-aggregation-framework)
7. [Python with PyMongo](#7-python-with-pymongo)
8. [Transactions, consistency and change streams](#8-transactions-consistency-and-change-streams)
9. [Administration with the CLI](#9-administration-with-the-cli)
10. [Amazon DocumentDB: provisioning and operations](#10-amazon-documentdb)
11. [Building an application](#11-building-an-application)
12. [Performance, security and cost](#12-performance-security-and-cost)
13. [Capstone projects](#13-capstone-projects)
14. [Cheat sheets](#14-cheat-sheets)
15. [Resources and self-assessment](#15-resources-and-self-assessment)

---

## 0. Roadmap

| Week | Focus | Outcome |
|------|-------|---------|
| 1 | Fundamentals, setup, CRUD (sections 1-3) | Comfortable in `mongosh`; can insert, query, update, delete |
| 2 | Data modeling and indexes (4-5) | Can design a schema and prove an index is used with `explain()` |
| 3 | Aggregation and PyMongo (6-7) | Can build reports in pipelines and drive everything from Python |
| 4 | Transactions, admin (8-9) | Can manage users, roles, backups, import/export from the CLI |
| 5 | DocumentDB on AWS (10) | Can provision, connect, monitor, snapshot, restore and fail over a cluster |
| 6 | Application build and capstone (11-13) | A deployed, tested API backed by DocumentDB |

**Working rules**

1. Type the code; don't paste it. Break it on purpose, then fix it.
2. Keep a `notes/` folder with one file per week: commands you used, errors you hit, fixes.
3. Run every lab on **local MongoDB first**, then repeat on DocumentDB and record the differences.

---

## 1. NoSQL fundamentals

### 1.1 What "NoSQL" means

NoSQL ("not only SQL") covers databases that don't use the relational table model. The main families:

| Family | Model | Examples | Good for |
|--------|-------|----------|----------|
| Document | JSON-like documents in collections | MongoDB, DocumentDB, Couchbase | Catalogs, profiles, content, event payloads |
| Key-value | key to opaque value | Redis, DynamoDB | Caches, sessions, simple lookups at huge scale |
| Wide-column | rows with dynamic columns | Cassandra, HBase | Time series, massive write throughput |
| Graph | nodes and edges | Neo4j, Neptune | Relationships, recommendations, fraud |

This guide covers the **document** model.

### 1.2 Vocabulary mapping

| Relational | MongoDB / DocumentDB |
|------------|---------------------|
| Database | Database |
| Table | Collection |
| Row | Document (BSON) |
| Column | Field |
| JOIN | `$lookup` or, better, embedding |
| Primary key | `_id` (auto-generated `ObjectId` if omitted) |
| Schema | Flexible; optionally enforced with `$jsonSchema` validation |

### 1.3 Core trade-offs

- **Flexible schema:** fields can differ between documents, so you can evolve without migrations. You pay for it with discipline: the *application* owns the schema unless you add validation.
- **Model for access patterns, not for entities.** In SQL you normalize first and query later. In document databases you ask "how will the app read this?" first, then shape documents to match.
- **Scale-out:** MongoDB shards; DocumentDB scales reads with up to 15 replicas on shared storage and offers elastic (sharded) clusters.
- **Consistency:** single-document operations are atomic. Multi-document transactions exist but cost performance; good modeling usually avoids needing them.
- **BASE vs ACID:** many NoSQL systems trade strict consistency for availability. MongoDB and DocumentDB give you tunable read/write concerns.

### 1.4 BSON types you must know

`String`, `Int32`, `Int64`, `Double`, `Decimal128` (use for money), `Boolean`, `Date`, `ObjectId`, `Array`, `Object`, `Binary`, `Null`.

> **Checkpoint 1:** In your own words, explain when you would embed vs reference, and why `Decimal128` beats `Double` for prices.

---

## 2. Lab environment setup

### 2.1 Local MongoDB with Docker

Docker runs MongoDB in a container, so you don't install MongoDB itself on your machine. This section covers Windows first, then the commands that apply on any OS.

#### 2.1.1 What Docker Desktop is, and where it lives (Windows)

You install **Docker Desktop**, a normal Windows application. You don't download it into a project folder.

| Question | Answer |
|----------|--------|
| Where is it installed? | Like most Windows apps, under `C:\Program Files\Docker\Docker`. Accept the default location. |
| Does it run as a Windows service? | Partly. The app (system tray whale icon) starts with Windows, and it installs a background helper service ("Docker Desktop Service") that the app manages. You don't configure the service by hand. |
| Where do my containers, images and data live? | Inside a virtual disk managed by Docker (with the WSL 2 backend, a `.vhdx` file under your user profile). They are **not** in your project folder. |
| Which folder do I run commands in? | Any folder. `docker run` and `docker exec` work from anywhere. Use a project folder such as `C:\Users\<you>\nosql-lab` only for your Python code and scripts. |
| Does it use a lot of resources? | It runs a lightweight Linux VM through WSL 2, so expect noticeable RAM use while it's running. You can limit it in `%UserProfile%\.wslconfig` (see below). |

> **Licensing.** Docker Desktop is free for personal use, education, and small businesses. Larger companies need a paid subscription. If you're on a work laptop, check your company policy first. An alternative that avoids Docker Desktop is installing MongoDB Community Server directly (see 2.1.6).

#### 2.1.2 Prerequisites

- Windows 11, or Windows 10 version 22H2 or later, 64-bit.
- **Virtualization enabled** in BIOS/UEFI. Check: open Task Manager, go to *Performance*, then *CPU*, and look for "Virtualization: Enabled". If it says Disabled, enable Intel VT-x / AMD-V in the BIOS.
- **WSL 2** (Windows Subsystem for Linux). The Docker installer can set this up, or you can do it yourself. Open **PowerShell as Administrator**:

```powershell
wsl --install
wsl --update
wsl --status
```
Restart Windows if prompted.

#### 2.1.3 Install Docker Desktop

**Option A: installer (simplest)**
1. Download Docker Desktop for Windows from <https://www.docker.com/products/docker-desktop/>.
2. Run `Docker Desktop Installer.exe`.
3. Keep **"Use WSL 2 instead of Hyper-V"** ticked.
4. Finish, restart if asked, then start **Docker Desktop** from the Start menu and accept the terms.
5. Wait until the whale icon in the system tray says Docker is running.

**Option B: winget (one command)**
```powershell
winget install -e --id Docker.DockerDesktop
```
Restart Windows afterwards, then launch Docker Desktop once.

**Useful settings** (Docker Desktop, then the gear icon):
- *General*: tick "Start Docker Desktop when you sign in" if you want it always ready, or untick it to save RAM and start it only for lab sessions.
- *General*: keep "Use the WSL 2 based engine" on.
- To cap memory and CPU, create or edit `%UserProfile%\.wslconfig`, then run `wsl --shutdown` and restart Docker Desktop:
```ini
[wsl2]
memory=4GB
processors=2
```

#### 2.1.4 Verify the installation

Open **PowerShell** or **Windows Terminal** (any folder):

```powershell
docker --version
docker run --rm hello-world
```
You should see "Hello from Docker!". If `docker` is not recognized, close and reopen the terminal, and make sure Docker Desktop is running.

#### 2.1.5 Run MongoDB in a container

PowerShell doesn't use the `\` line-continuation of the Linux examples, so use a single line (or a backtick `` ` `` for continuation). This works on every OS:

```powershell
docker run -d --name mongo-lab -p 27017:27017 -v mongo-lab-data:/data/db mongo:8
```

What each part does:
- `-d` runs it in the background.
- `--name mongo-lab` gives the container a name you can refer to.
- `-p 27017:27017` publishes MongoDB's port on your machine, so tools and Python can reach `localhost:27017`.
- `-v mongo-lab-data:/data/db` stores the database in a **named Docker volume**, so your data survives if you stop or remove the container. Use a named volume rather than a Windows folder path; it is faster and avoids permission issues.
- `mongo:8` is the image (MongoDB 8.x) that Docker downloads the first time.

Open a shell inside the container:

```powershell
docker exec -it mongo-lab mongosh
```
Type `db.runCommand({ ping: 1 })` and expect `{ ok: 1 }`. Type `exit` to leave.

**Everyday container commands**
```powershell
docker ps                       # running containers
docker ps -a                    # all containers, including stopped
docker stop mongo-lab           # stop (data is kept)
docker start mongo-lab          # start again
docker logs mongo-lab --tail 50
docker rm -f mongo-lab          # remove the container (the volume and your data remain)
docker volume ls                # list volumes
docker volume rm mongo-lab-data # delete the data permanently
```

**Troubleshooting (Windows)**

| Symptom | Fix |
|---|---|
| "Docker Desktop - WSL needs updating" or WSL errors | Run `wsl --update` in an admin PowerShell, then restart Docker Desktop. |
| "Virtualization must be enabled" | Enable VT-x / AMD-V in BIOS, as in 2.1.2. |
| `docker: command not found` | Start Docker Desktop, then reopen the terminal. |
| `port is already allocated` on 27017 | Another MongoDB is using the port. Stop it, or map a different host port: `-p 27018:27017` and connect to `localhost:27018`. |
| Docker eats too much RAM | Set limits in `.wslconfig` (2.1.3) and run `wsl --shutdown`. |
| Slow file access | Keep project files inside the WSL Linux filesystem or on `C:`, and avoid bind-mounting network drives. |

> From here on, the guide's `docker` commands are the same on Windows; only the multi-line `\` examples need to be joined onto one line (or use a backtick `` ` `` in PowerShell).

#### 2.1.6 Alternative without Docker

If you can't use Docker Desktop, install **MongoDB Community Server** from <https://www.mongodb.com/try/download/community>. Choose the MSI installer and tick "Install MongoDB as a Service". It installs under `C:\Program Files\MongoDB\Server\<version>` and runs as a **Windows service** named `MongoDB`, listening on `localhost:27017`. Manage it from an admin PowerShell:
```powershell
Get-Service MongoDB
Stop-Service MongoDB
Start-Service MongoDB
```
This guide's labs are the same either way. Section 8.2 (a local replica set for transactions) is simplest with Docker, so prefer Docker if you can.

### 2.2 Python environment

```bash
mkdir nosql-lab && cd nosql-lab
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install "pymongo[srv]" python-dotenv faker pytest fastapi uvicorn pydantic boto3
pip freeze > requirements.txt
```

### 2.3 Tools

| Tool | Purpose | Install |
|------|---------|---------|
| `mongosh` | Interactive shell (the main CLI) | <https://www.mongodb.com/try/download/shell> |
| MongoDB Database Tools | `mongodump`, `mongorestore`, `mongoexport`, `mongoimport` | <https://www.mongodb.com/try/download/database-tools> |
| MongoDB Compass | GUI "workbench": browse, query, explain, index | <https://www.mongodb.com/try/download/compass> |
| AWS CLI v2 | Provision and manage DocumentDB | <https://aws.amazon.com/cli/> |
| Studio 3T or DBeaver | Alternative GUI workbenches that work with DocumentDB | optional |

### 2.4 Smoke test

```python
# smoke_test.py
from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")
print(client.admin.command("ping"))   # {'ok': 1.0}
```

### 2.5 Sample data generator (used by later labs)

```python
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

def seed(n_customers=1000, n_products=200, n_orders=5000):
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
```

> **Lab 2:** Run `python seed.py`, then open Compass, connect to `mongodb://localhost:27017`, and browse the `shop` database.

---

## 3. CRUD with mongosh

Start the shell: `mongosh "mongodb://localhost:27017/shop"`

### 3.1 Create

```javascript
db.customers.insertOne({ name: "Asha Rao", email: "asha@example.com", country: "IN", tags: ["vip"] })

db.customers.insertMany([
  { name: "Liam Chen",  email: "liam@example.com", country: "SG" },
  { name: "Sofia Diaz", email: "sofia@example.com", country: "BR" }
], { ordered: false })       // continue past individual failures
```

### 3.2 Read

```javascript
db.customers.find({ country: "IN" })
db.customers.findOne({ email: "asha@example.com" })

// comparison, logical and array operators
db.products.find({ price: { $gte: Decimal128("50"), $lt: Decimal128("100") } })
db.customers.find({ $or: [{ country: "IN" }, { country: "SG" }] })
db.customers.find({ tags: "vip" })                     // array contains
db.customers.find({ tags: { $all: ["vip", "beta"] } })
db.customers.find({ tags: { $size: 0 } })
db.products.find({ "attrs.color": "Red" })             // dot notation for nested

// projection, sort, paging
db.customers.find({}, { name: 1, email: 1, _id: 0 }).sort({ created_at: -1 }).skip(20).limit(10)

db.orders.countDocuments({ status: "paid" })
db.customers.distinct("country")
```

### 3.3 Update

```javascript
db.products.updateOne({ sku: "SKU-00001" }, { $set: { stock: 42 }, $currentDate: { updated_at: true } })
db.products.updateMany({ category: "toys" }, { $inc: { stock: 10 } })        #adds or includes 10 to current stock

// array operators
db.customers.updateOne({ email: "asha@example.com" }, { $addToSet: { tags: "beta" } })      #adds a node/field. tags was not in the json. its get added.
db.customers.updateOne({ email: "asha@example.com" }, { $pull: { tags: "beta" } })          #removes the field value. tag remain in json. value is removed.

// upsert
db.products.updateOne({ sku: "SKU-99999" }, { $setOnInsert: { name: "New item" }, $inc: { stock: 5 } }, { upsert: true })

// atomic read-modify-write
db.products.findOneAndUpdate({ sku: "SKU-00001", stock: { $gt: 0 } }, { $inc: { stock: -1 } }, { returnDocument: "after" })  #returns the record 
```

### 3.4 Delete

```javascript
db.orders.deleteOne({ _id: ObjectId("...") })    # 6b2997b988810b8249fe64f0
db.orders.deleteMany({ status: "cancelled", placed_at: { $lt: new Date("2025-01-01") } })
```

> **Always run the filter as a `find()` first** to see what a `deleteMany` or `updateMany` will touch.

### 3.5 Validation (a schema guard rail)

```javascript
db.createCollection("reviews", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["product_id", "rating", "created_at"],
    properties: {
      rating: { bsonType: "int", minimum: 1, maximum: 5 },
      comment: { bsonType: "string", maxLength: 2000 }
    }
  }},
  validationAction: "error"
})
```

> hint to switch DB run `use` command
> 
> **Lab 3:** (1) Find all `paid` orders over 1,000 placed in the last 30 days. (2) Mark every `new` order older than 60 days as `cancelled`. (3) Create a `reviews` collection with validation and prove it rejects `rating: 9`.
> 
> **Checkpoint 3:** What is the difference between `$set` and replacing a document with `replaceOne`? What does `ordered: false` change?
>
> $set modifies specific fields while keeping the rest of the document intact, whereas replaceOne overwrites the entire document (except its _id) with a brand-new one.
>
> setting ordered: false allows bulk write operations to continue executing remaining tasks even if one of them fails.

---

## 4. Data modeling

### 4.1 Embed or reference?

| Embed when | Reference when |
|-----------|----------------|
| Data is read together ("contains" relationship) | Data is large or grows without bound |
| Child belongs to exactly one parent | Child is shared by many parents |
| Child changes rarely or only with the parent | Child changes independently and often |
| Total size stays far below the 16 MB document limit | You need to query the child on its own |

### 4.2 Patterns with examples

**One-to-few: embed.**
```json
{ "_id": 1, "name": "Asha", "addresses": [
  { "type": "home", "city": "Chennai" }, { "type": "work", "city": "Bengaluru" } ] }
```

**One-to-many (bounded): embed order lines inside the order**, as in the seed data. An order and its lines are always read together.

**One-to-squillions: reference from the child side.** Log events point at a device:
```json
{ "device_id": ObjectId("..."), "ts": ISODate("..."), "temp": 21.4 }
```

**Extended reference: copy the few fields you always display.**
```json
{ "customer_id": ObjectId("..."), "customer_snapshot": { "name": "Asha Rao", "country": "IN" } }
```
Trade-off: reads become one query; you must decide how stale snapshots may be.

**Bucket pattern: group time-series points into one document per hour/day.**
```json
{ "sensor": "s1", "hour": ISODate("2026-12-21T10:00:00Z"), "count": 3,
  "readings": [ { "t": 5, "v": 21.1 }, { "t": 65, "v": 21.3 }, { "t": 125, "v": 21.2 } ] }
```
```javascript
db.readings.updateOne(
  { sensor: "s1", hour: ISODate("2026-12-21T10:00:00Z"), count: { $lt: 200 } },
  { $push: { readings: { t: 185, v: 21.5 } }, $inc: { count: 1 } },
  { upsert: true })
```

**Computed pattern: store derived values you read often** (e.g. `order.total`, `product.review_count`), and update them on write.

**Schema versioning:** add `schema_version: 2` to documents and let the app migrate lazily on read.

**Anti-patterns to avoid**
- Unbounded arrays (a "comments" array that grows forever).
- Massive documents "just in case".
- Modeling like SQL (reference everything, then `$lookup` everywhere).
- Hundreds of collections with one document each.

### 4.3 Modeling exercise

Design the collections for a **blog platform** (users, posts, comments, tags, likes). For each, write down: the top 5 queries, embed vs reference decision, and indexes. Then compare with a peer or the notes in [MongoDB Schema Design Patterns](https://www.mongodb.com/blog/post/building-with-patterns-a-summary).

> **Checkpoint 4:** Why is an unbounded array a problem even if each element is small?

---

## 5. Indexing and query performance

### 5.1 Index types

```javascript
db.customers.createIndex({ email: 1 }, { unique: true })               // single field + uniqueness
db.orders.createIndex({ customer_id: 1, placed_at: -1 })               // compound
db.customers.createIndex({ tags: 1 })                                  // multikey (arrays)
db.sessions.createIndex({ created_at: 1 }, { expireAfterSeconds: 3600 }) // TTL
db.orders.createIndex({ status: 1 }, { partialFilterExpression: { status: { $in: ["new", "paid"] } } })
db.products.createIndex({ name: "text" })                              // text search (MongoDB; check DocumentDB support)
db.coupons.createIndex({ code: 1 }, { sparse: true })                  // only docs that have the field
```

### 5.2 The ESR rule for compound indexes

Order fields: **E**quality, then **S**ort, then **R**ange.

```javascript
// Query: status == "paid", sorted by placed_at desc, total > 100
db.orders.createIndex({ status: 1, placed_at: -1, total: 1 })
```

### 5.3 Prove an index is used

```javascript
db.orders.find({ status: "paid" }).sort({ placed_at: -1 }).explain("executionStats")
```
Read these fields: `winningPlan.stage`/`inputStage.stage` (want `IXSCAN`, not `COLLSCAN`), `totalDocsExamined` vs `nReturned` (should be close), `executionTimeMillis`.

A **covered query** (all fields come from the index, `totalDocsExamined: 0`):
```javascript
db.customers.createIndex({ country: 1, email: 1 })
db.customers.find({ country: "IN" }, { email: 1, _id: 0 }).explain("executionStats")
```

### 5.4 Manage indexes

```javascript
db.orders.getIndexes()
db.orders.dropIndex("status_1")
db.orders.aggregate([{ $indexStats: {} }])   // find unused indexes
```

> **DocumentDB notes.** Query plans and `explain()` output can differ from MongoDB (the AWS docs say so), and you can force an index with `hint()`. Every index costs write throughput and storage, so create only the ones your queries need.

> **Lab 5:** Run the query in 5.3 *before* and *after* creating the index. Record `totalDocsExamined` and `executionTimeMillis` for both in your notes.
> **Checkpoint 5:** Why does the order of fields in a compound index matter? What does a TTL index do and when does it delete?

---

## 6. Aggregation framework

A pipeline is a list of stages; each stage transforms the stream of documents.

### 6.1 Core stages

`$match` (filter, put first so it can use indexes), `$project`/`$addFields`/`$set`, `$group`, `$sort`, `$limit`, `$skip`, `$unwind`, `$lookup`, `$facet`, `$bucket`, `$count`, `$out`/`$merge`.

### 6.2 Examples (run these in `mongosh`)

**Revenue per country (join orders to customers):**
```javascript
db.orders.aggregate([
  { $match: { status: { $in: ["paid", "shipped", "delivered"] } } },
  { $lookup: { from: "customers", localField: "customer_id", foreignField: "_id", as: "cust" } },
  { $unwind: "$cust" },
  { $group: { _id: "$cust.country", revenue: { $sum: "$total" }, orders: { $sum: 1 } } },
  { $sort: { revenue: -1 } }
])
```

**Top 10 products by units sold (unwind the embedded lines):**
```javascript
db.orders.aggregate([
  { $unwind: "$lines" },
  { $group: { _id: "$lines.sku", units: { $sum: "$lines.qty" } } },
  { $sort: { units: -1 } },
  { $limit: 10 }
])
```

**Monthly sales trend:**
```javascript
db.orders.aggregate([
  { $group: { _id: { $dateTrunc: { date: "$placed_at", unit: "month" } }, sales: { $sum: "$total" } } },
  { $sort: { _id: 1 } }
])
```
(`$dateTrunc` needs a recent server version; on older engines use `$dateToString` with `{ format: "%Y-%m" }`.)

**Multiple reports in one pass:**
```javascript
db.products.aggregate([
  { $facet: {
      byCategory: [{ $group: { _id: "$category", n: { $sum: 1 } } }],
      priceBands: [{ $bucket: { groupBy: "$price", boundaries: [0, 50, 100, 250, 1000], default: "other" } }]
  }}
])
```

### 6.3 Tips

- `$match` and `$sort` early; add `$project` to cut fields before expensive stages.
- `$lookup` is a join: fine for reports, a smell on hot request paths.
- Large sorts or groups may need `allowDiskUse: true`.
- DocumentDB supports most, not all, stages and operators. Check the supported list before porting a pipeline.

> **Lab 6:** Write a pipeline that returns each customer's lifetime value and their rank within their country.
> **Checkpoint 6:** Why put `$match` first? What is the cost of `$lookup`?

---

## 7. Python with PyMongo

### 7.1 Connection and CRUD

```python
# crud_demo.py
from datetime import datetime, timezone
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError

client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=5000)
db = client["shop"]
customers = db["customers"]

customers.create_index([("email", ASCENDING)], unique=True)

# Create
try:
    res = customers.insert_one({"name": "Ravi", "email": "ravi@example.com",
                                "created_at": datetime.now(timezone.utc)})
    print("inserted", res.inserted_id)
except DuplicateKeyError:
    print("email already exists")

# Read
doc = customers.find_one({"email": "ravi@example.com"})
for c in customers.find({"country": "IN"}, {"name": 1, "email": 1}).sort("name", ASCENDING).limit(5):
    print(c)

# Update
r = customers.update_one({"email": "ravi@example.com"}, {"$set": {"country": "IN"}, "$inc": {"logins": 1}})
print(r.matched_count, r.modified_count)

# Delete
print(customers.delete_one({"email": "ravi@example.com"}).deleted_count)
```

### 7.2 Bulk operations (much faster than loops)

```python
from pymongo import InsertOne, UpdateOne, DeleteOne

ops = [
    InsertOne({"sku": "SKU-X1", "stock": 5}),
    UpdateOne({"sku": "SKU-00001"}, {"$inc": {"stock": -1}}),
    DeleteOne({"sku": "SKU-OLD"}),
]
result = db.products.bulk_write(ops, ordered=False)
print(result.bulk_api_result)
```

### 7.3 Pagination: skip vs keyset

```python
# skip/limit gets slow on deep pages
page = list(db.orders.find().sort("_id", 1).skip(10_000).limit(20))

# keyset ("seek") pagination stays fast: remember the last _id
def next_page(last_id=None, size=20):
    q = {"_id": {"$gt": last_id}} if last_id else {}
    return list(db.orders.find(q).sort("_id", 1).limit(size))
```

### 7.4 Aggregation from Python

```python
pipeline = [
    {"$match": {"status": "paid"}},
    {"$group": {"_id": "$customer_id", "spent": {"$sum": "$total"}}},
    {"$sort": {"spent": -1}},
    {"$limit": 5},
]
for row in db.orders.aggregate(pipeline, allowDiskUse=True):
    print(row)
```

### 7.5 Working with types: dates and decimals

```python
from bson.decimal128 import Decimal128
from decimal import Decimal

price = Decimal128(Decimal("19.99"))
db.products.update_one({"sku": "SKU-00001"}, {"$set": {"price": price}})
back = db.products.find_one({"sku": "SKU-00001"})["price"].to_decimal()   # Decimal('19.99')

# Always store UTC datetimes. Make PyMongo return tz-aware values:
client = MongoClient("mongodb://localhost:27017", tz_aware=True)
```

### 7.6 Typed models with Pydantic

```python
from pydantic import BaseModel, EmailStr, Field
from bson import ObjectId

class CustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    country: str = Field(pattern=r"^[A-Z]{2}$")

def to_public(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc
```
(`EmailStr` needs `pip install email-validator`.)

### 7.7 Async option

```python
# pip install pymongo   (PyMongo 4.9+ ships the native async API: AsyncMongoClient)
import asyncio
from pymongo import AsyncMongoClient

async def main():
    client = AsyncMongoClient("mongodb://localhost:27017")
    print(await client.shop.customers.count_documents({}))
    await client.close()

asyncio.run(main())
```
If your installed PyMongo predates this, upgrade it. Check the driver docs for the API your version provides, and confirm it works against your DocumentDB engine version.

> **Lab 7:** Write a CLI script `report.py` that prints (a) top 5 customers by spend, (b) revenue per month, (c) products with stock below 10, using only PyMongo.
> **Checkpoint 7:** When is `bulk_write` better than a loop of `insert_one`? Why is keyset pagination faster than `skip`?

---

## 8. Transactions, consistency and change streams

### 8.1 Atomicity levels

- A **single-document** write is atomic, including embedded arrays. Model so that one document holds what must change together.
- **Multi-document transactions** need a replica set (local MongoDB must be started as one; DocumentDB clusters are always replica-set style). DocumentDB supports explicit transactions from engine 4.0 onward.

### 8.2 Local replica set for practice

```bash
docker rm -f mongo-lab
docker run -d --name mongo-rs -p 27017:27017 mongo:8 --replSet rs0 --bind_ip_all
docker exec mongo-rs mongosh --eval 'rs.initiate({_id:"rs0",members:[{_id:0,host:"localhost:27017"}]})'
# connect with: mongodb://localhost:27017/?replicaSet=rs0&directConnection=true
```

### 8.3 Transaction in PyMongo: transfer stock safely

```python
from pymongo import MongoClient, WriteConcern, ReadPreference
from pymongo.read_concern import ReadConcern

client = MongoClient("mongodb://localhost:27017/?replicaSet=rs0&directConnection=true")
db = client.shop

def place_order(customer_id, sku, qty):
    def txn(session):
        p = db.products.find_one_and_update(
            {"sku": sku, "stock": {"$gte": qty}},
            {"$inc": {"stock": -qty}},
            session=session)
        if not p:
            raise ValueError("insufficient stock")
        db.orders.insert_one(
            {"customer_id": customer_id, "status": "new", "lines": [{"sku": sku, "qty": qty}]},
            session=session)

    with client.start_session() as s:
        s.with_transaction(txn,
            read_concern=ReadConcern("snapshot"),
            write_concern=WriteConcern("majority"),
            read_preference=ReadPreference.PRIMARY)
```
`with_transaction` automatically retries transient errors. Keep transactions short: small, fast, and well under the 60 s default lifetime.

### 8.4 Concerns in one table

| Setting | Meaning | Typical use |
|---------|---------|------------|
| `w: 1` | Primary acknowledged | Default; fastest |
| `w: "majority"` | Majority of nodes acknowledged | Important writes; use for transactions |
| `readConcern: "majority"` | Only majority-committed data | Avoid reading data that may roll back |
| `readPreference: secondaryPreferred` | Reads can go to replicas | Scale reads, accept slight staleness |

### 8.5 Change streams (event-driven apps)

```python
with db.orders.watch([{"$match": {"operationType": {"$in": ["insert", "update"]}}}],
                     full_document="updateLookup") as stream:
    for change in stream:
        print(change["operationType"], change["fullDocument"]["_id"])
```
DocumentDB supports change streams but they must be **enabled per collection** and have a limited retention window:
```javascript
db.adminCommand({ modifyChangeStreams: 1, database: "shop", collection: "orders", enable: true })
```

> **Lab 8:** Build the `place_order` flow, then run it from 20 threads against a product with stock 10. Verify stock never goes negative and exactly 10 orders succeed.
> **Checkpoint 8:** Which of your collections truly need a transaction, and could better modeling remove the need?

---

## 9. Administration with the CLI

### 9.1 Server inspection (`mongosh`)

```javascript
db.version()
db.getName(); show dbs; show collections
db.stats()                          // size, objects, indexes
db.orders.stats()                   // per-collection
db.serverStatus().connections       // current/available connections
db.currentOp({ active: true, secs_running: { $gt: 5 } })   // long-running ops
db.killOp(<opid>)
```

### 9.2 Users and roles (RBAC)

```javascript
use admin
db.createUser({ user: "app_rw", pwd: passwordPrompt(), roles: [{ role: "readWrite", db: "shop" }] })
db.createUser({ user: "report_ro", pwd: passwordPrompt(), roles: [{ role: "read", db: "shop" }] })
db.getUsers()
db.updateUser("app_rw", { roles: [{ role: "readWrite", db: "shop" }] })
db.changeUserPassword("app_rw", passwordPrompt())
db.dropUser("report_ro")
```
**Principle of least privilege:** the application user gets `readWrite` on one database, never `root`. DocumentDB has built-in roles such as `read`, `readWrite`, `readAnyDatabase`, `readWriteAnyDatabase`, `dbAdmin`, `userAdmin`, `clusterAdmin`; create the users from the master user.

### 9.3 Backup, restore, import, export

```bash
# Logical backup of one database (works against MongoDB and DocumentDB)
mongodump --uri="mongodb://localhost:27017" --db=shop --out=./backup --gzip
mongorestore --uri="mongodb://localhost:27017" --gzip --nsInclude="shop.*" ./backup

# Single collection to and from JSON/CSV
mongoexport --uri="mongodb://localhost:27017/shop" --collection=customers --out=customers.json
mongoimport --uri="mongodb://localhost:27017/shop" --collection=customers_copy --file=customers.json
mongoexport --uri="mongodb://localhost:27017/shop" -c customers --type=csv --fields=name,email,country --out=customers.csv
```
Use `--ssl`/TLS flags and the CA bundle when connecting to DocumentDB (see section 10).

### 9.4 Maintenance tasks

```javascript
db.runCommand({ collMod: "orders", validator: { /* ... */ } })      // change validation
db.orders.renameCollection("orders_archive")
db.orders.drop()
db.runCommand({ ping: 1 })
```

### 9.5 Profiling slow queries (MongoDB)

```javascript
db.setProfilingLevel(1, { slowms: 100 })
db.system.profile.find().sort({ ts: -1 }).limit(5)
```
On DocumentDB the profiler is turned on through the cluster **parameter group** (`profiler`, `profiler_threshold_ms`) and logs go to CloudWatch Logs; see 10.6.

### 9.6 Admin from Python

```python
import json
admin = client.admin
print(admin.command("serverStatus")["connections"])
print(json.dumps(client.shop.command("dbStats"), default=str, indent=2))
for op in admin.aggregate([{"$currentOp": {"allUsers": True}}]):
    print(op.get("opid"), op.get("ns"), op.get("secs_running"))
```

> **Lab 9:** (1) Create an `app_rw` user and a `report_ro` user and prove `report_ro` cannot write. (2) Take a `mongodump`, drop the `shop` database, restore it, verify counts. (3) Export customers to CSV.
> **Checkpoint 9:** What is the difference between a logical backup (`mongodump`) and a storage snapshot? When do you need each?

---

## 10. Amazon DocumentDB

### 10.1 Architecture in one picture

```
 Your app (EC2 / ECS / Lambda in the VPC)
        |  TLS
        v
 Cluster endpoint ---> Primary instance (writes + reads)
 Reader endpoint  ---> Replica instances (up to 15, reads)
        \________ shared, distributed storage (6 copies across 3 AZs, auto-grows) ________/
```
- Compute (instances) and storage are separate. Replicas share the same storage, so they add read capacity with very low replication lag, and are also failover targets.
- The cluster lives **inside a VPC**. There is no public endpoint. Reach it from EC2, a bastion host, VPN, or an SSH tunnel.
- **Encryption at rest** (KMS) must be chosen when the cluster is created. **TLS in transit** is on by default.
- DocumentDB comes in **instance-based clusters** and **elastic clusters** (sharded); this guide uses instance-based.

### 10.2 Prerequisites

```bash
aws configure                        # access key, secret, region (e.g. ap-south-1)
export AWS_REGION=ap-south-1
export VPC_ID=<your-vpc-id>
aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC_ID --query 'Subnets[].[SubnetId,AvailabilityZone]' --output table
```
You need subnets in **at least two Availability Zones**.

### 10.3 Provision a cluster with the CLI

```bash
# 1. Subnet group
aws docdb create-db-subnet-group \
  --db-subnet-group-name lab-docdb-subnets \
  --db-subnet-group-description "DocDB lab" \
  --subnet-ids subnet-aaa subnet-bbb

# 2. Security group allowing 27017 from your app's security group only
aws ec2 create-security-group --group-name docdb-lab-sg --description "DocDB lab" --vpc-id $VPC_ID
aws ec2 authorize-security-group-ingress --group-id sg-DOCDB \
  --protocol tcp --port 27017 --source-group sg-APP

# 3. Custom parameter group (so you can switch TLS/profiler/TTL settings)
aws docdb create-db-cluster-parameter-group \
  --db-cluster-parameter-group-name lab-docdb-params \
  --db-parameter-group-family docdb8.0 \
  --description "DocDB lab params"
# Check available families first if unsure:  aws docdb describe-db-engine-versions --engine docdb --query 'DBEngineVersions[].DBParameterGroupFamily'

# 4. Cluster (password kept in Secrets Manager, never on the command line)
aws docdb create-db-cluster \
  --db-cluster-identifier lab-docdb \
  --engine docdb \
  --master-username docdbadmin \
  --manage-master-user-password \
  --db-subnet-group-name lab-docdb-subnets \
  --vpc-security-group-ids sg-DOCDB \
  --db-cluster-parameter-group-name lab-docdb-params \
  --storage-encrypted \
  --backup-retention-period 7 \
  --deletion-protection

# 5. Instances: a primary plus one replica in another AZ
aws docdb create-db-instance --db-instance-identifier lab-docdb-1 \
  --db-instance-class db.t4g.medium --engine docdb --db-cluster-identifier lab-docdb
aws docdb create-db-instance --db-instance-identifier lab-docdb-2 \
  --db-instance-class db.t4g.medium --engine docdb --db-cluster-identifier lab-docdb

# 6. Wait and read the endpoints
aws docdb wait db-instance-available --db-instance-identifier lab-docdb-1
aws docdb describe-db-clusters --db-cluster-identifier lab-docdb \
  --query 'DBClusters[0].[Endpoint,ReaderEndpoint,MasterUserSecret.SecretArn]'
```
Flags such as `--manage-master-user-password` and the engine/parameter group family depend on your AWS CLI and engine version. If a command errors, run `aws docdb <command> help` and check the current docs.

> **Cost warning.** Instances bill by the hour while they exist, even when idle. Use the smallest class for labs, and **stop or delete the cluster when you finish** (section 10.9).

### 10.4 Connect

**Step 1: get a host inside the VPC.** Either launch a small EC2 instance in the same VPC (with `sg-APP`), or tunnel from your laptop through a bastion:
```bash
ssh -i key.pem -N -L 27017:lab-docdb.cluster-xxxx.ap-south-1.docdb.amazonaws.com:27017 ec2-user@<bastion-ip>
```
(When tunneling, TLS hostname verification will fail against `localhost`; use `tlsAllowInvalidHostnames` for the lab only, never in production.)

**Step 2: download the CA bundle.**
```bash
curl -o global-bundle.pem https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem
```

**Step 3: connect with `mongosh`.**
```bash
mongosh --tls --tlsCAFile global-bundle.pem \
  "mongodb://docdbadmin@lab-docdb.cluster-xxxx.ap-south-1.docdb.amazonaws.com:27017/?replicaSet=rs0&readPreference=secondaryPreferred&retryWrites=false"
# password prompt appears; fetch it from Secrets Manager:
aws secretsmanager get-secret-value --secret-id <SecretArn> --query SecretString --output text
```

**Connection string rules for DocumentDB**
- Use the **cluster endpoint** for writes and the **reader endpoint** (or `readPreference=secondaryPreferred`) for read scaling.
- Add `replicaSet=rs0`.
- Use `retryWrites=false` on engine versions that don't support retryable writes (3.6 and 4.0). Confirm in the docs for your version.
- Keep `tls=true` and pass the CA file.

**Connect from Python:**
```python
# docdb_connect.py
import os, json, boto3
from pymongo import MongoClient

def get_credentials(secret_arn: str) -> dict:
    sm = boto3.client("secretsmanager")
    return json.loads(sm.get_secret_value(SecretId=secret_arn)["SecretString"])

creds = get_credentials(os.environ["DOCDB_SECRET_ARN"])

client = MongoClient(
    host=os.environ["DOCDB_HOST"],                  # cluster endpoint
    port=27017,
    username=creds["username"],
    password=creds["password"],
    tls=True,
    tlsCAFile="global-bundle.pem",
    replicaSet="rs0",
    readPreference="secondaryPreferred",
    retryWrites=False,
    authMechanism="SCRAM-SHA-1",    # DocumentDB default; SCRAM-SHA-256 on newer engines — check docs
    maxPoolSize=50,
    serverSelectionTimeoutMS=5000,
)
print(client.admin.command("ping"))
```
> Which `authMechanism` your engine accepts depends on its version; if authentication fails, check the docs for the SCRAM variant it uses.

### 10.5 Admin tasks on DocumentDB

**Create application users (as the master user, in `mongosh`):**
```javascript
use admin
db.createUser({ user: "app_rw", pwd: passwordPrompt(), roles: [{ role: "readWrite", db: "shop" }] })
```

**Scale and fail over:**
```bash
# Add a read replica
aws docdb create-db-instance --db-instance-identifier lab-docdb-3 --db-instance-class db.t4g.medium \
  --engine docdb --db-cluster-identifier lab-docdb

# Resize an instance (brief interruption on that instance)
aws docdb modify-db-instance --db-instance-identifier lab-docdb-2 --db-instance-class db.r6g.large --apply-immediately

# Manual failover to a chosen replica (practise this: watch your app reconnect)
aws docdb failover-db-cluster --db-cluster-identifier lab-docdb --target-db-instance-identifier lab-docdb-2
```

**Parameters (TLS, profiler, TTL monitor, change-stream retention):**
```bash
aws docdb describe-db-cluster-parameters --db-cluster-parameter-group-name lab-docdb-params \
  --query 'Parameters[].[ParameterName,ParameterValue,IsModifiable]' --output table

aws docdb modify-db-cluster-parameter-group --db-cluster-parameter-group-name lab-docdb-params \
  --parameters ParameterName=profiler,ParameterValue=enabled,ApplyMethod=immediate \
               ParameterName=profiler_threshold_ms,ParameterValue=100,ApplyMethod=immediate
```
Enable CloudWatch log export for slow-operation (profiler) and audit logs:
```bash
aws docdb modify-db-cluster --db-cluster-identifier lab-docdb \
  --cloudwatch-logs-export-configuration '{"EnableLogTypes":["profiler"]}' --apply-immediately
```

### 10.6 Backup and recovery

DocumentDB takes **continuous automatic backups** within your retention window (1 to 35 days), enabling point-in-time restore. You can also take **manual snapshots** that persist until you delete them.

```bash
# Manual snapshot
aws docdb create-db-cluster-snapshot --db-cluster-identifier lab-docdb \
  --db-cluster-snapshot-identifier lab-docdb-before-change

# Restore a snapshot to a NEW cluster (restores never overwrite the original)
aws docdb restore-db-cluster-from-snapshot --db-cluster-identifier lab-docdb-restored \
  --snapshot-identifier lab-docdb-before-change --engine docdb \
  --db-subnet-group-name lab-docdb-subnets --vpc-security-group-ids sg-DOCDB
# A restored cluster has NO instances yet: add at least one with create-db-instance.

# Point-in-time restore (to a new cluster)
aws docdb restore-db-cluster-to-point-in-time --db-cluster-identifier lab-docdb-pitr \
  --source-db-cluster-identifier lab-docdb --restore-to-time 2026-12-21T09:30:00Z \
  --db-subnet-group-name lab-docdb-subnets --vpc-security-group-ids sg-DOCDB
```
Run a **restore drill**: delete a collection, restore to a point just before, and verify the data. An untested backup is not a backup.

### 10.7 Monitoring

| Metric (CloudWatch, namespace `AWS/DocDB`) | Watch for |
|---|---|
| `CPUUtilization` | Sustained > 70% means scale up or tune queries |
| `FreeableMemory` | Falling means the working set no longer fits in cache |
| `DatabaseConnections` | Approaching the instance limit means pool sizes are too big |
| `ReadLatency` / `WriteLatency` | Rising means indexes or capacity problems |
| `BufferCacheHitRatio` | Low means too much reading from storage |
| `VolumeBytesUsed` | Storage growth and cost |
| `DBClusterReplicaLagMaximum` | Replica staleness |

```bash
aws cloudwatch get-metric-statistics --namespace AWS/DocDB --metric-name CPUUtilization \
  --dimensions Name=DBInstanceIdentifier,Value=lab-docdb-1 \
  --start-time $(date -u -d '-1 hour' +%FT%TZ) --end-time $(date -u +%FT%TZ) \
  --period 300 --statistics Average
```
Create an alarm:
```bash
aws cloudwatch put-metric-alarm --alarm-name docdb-cpu-high --namespace AWS/DocDB \
  --metric-name CPUUtilization --dimensions Name=DBInstanceIdentifier,Value=lab-docdb-1 \
  --statistic Average --period 300 --evaluation-periods 3 --threshold 80 \
  --comparison-operator GreaterThanThreshold --alarm-actions <sns-topic-arn>
```

### 10.8 DocumentDB vs MongoDB: gotchas to test

DocumentDB emulates the MongoDB API, so verify rather than assume. Common differences to test in your own labs:
- `explain()` output and query planning differ; use `hint()` to force an index.
- Feature support varies by engine version (transactions, change streams, views, collation, certain aggregation stages and operators). Use the "Supported MongoDB APIs" page as the source of truth.
- Capped collections, certain index types, and some commands that don't apply to a managed service are unsupported.
- Admin commands you'd run on a self-managed server (`replSetReconfig`, `shardCollection`, etc.) are replaced by AWS APIs (`modify-db-cluster`, `failover-db-cluster`).
- Document and storage limits differ from MongoDB; the AWS docs list the quotas.

**Make a compatibility script** that runs your key queries and aggregations against both targets and diffs the results:
```python
# compat_check.py
import json, sys
from pymongo import MongoClient

def run(uri, **kw):
    db = MongoClient(uri, **kw).shop
    out = {}
    out["by_country"] = list(db.customers.aggregate([{"$group": {"_id": "$country", "n": {"$sum": 1}}}, {"$sort": {"_id": 1}}]))
    out["indexes"] = sorted(i["name"] for i in db.orders.list_indexes())
    return out

local = run("mongodb://localhost:27017")
# docdb = run("<docdb uri>", tls=True, tlsCAFile="global-bundle.pem", retryWrites=False)
print(json.dumps(local, default=str, indent=2))
```

### 10.9 Clean up (don't skip)

```bash
aws docdb modify-db-cluster --db-cluster-identifier lab-docdb --no-deletion-protection
aws docdb delete-db-instance --db-instance-identifier lab-docdb-2
aws docdb delete-db-instance --db-instance-identifier lab-docdb-1
aws docdb delete-db-cluster --db-cluster-identifier lab-docdb \
  --final-db-snapshot-identifier lab-docdb-final      # or --skip-final-snapshot for throwaway labs
```
To pause without deleting (instances stop for up to 7 days; storage still bills):
```bash
aws docdb stop-db-cluster  --db-cluster-identifier lab-docdb
aws docdb start-db-cluster --db-cluster-identifier lab-docdb
```

> **Lab 10:** Provision a cluster, connect from EC2 with `mongosh`, load the seed data, take a snapshot, delete a collection, restore the snapshot to a new cluster and compare counts, run a manual failover while a Python loop keeps reading and writing, then delete everything.
> **Checkpoint 10:** Why do restores create a new cluster? What is the difference between the cluster endpoint and the reader endpoint? Why does a restored cluster show no instances?

---

## 11. Building an application

### 11.1 Project layout

```
nosql-app/
├── app/
│   ├── config.py
│   ├── db.py
│   ├── models.py
│   ├── repositories/
│   │   └── orders.py
│   ├── services/
│   │   └── orders.py
│   └── main.py              # FastAPI
├── scripts/
│   ├── seed.py
│   └── create_indexes.py
├── tests/
│   └── test_orders.py
├── .env.example
├── Dockerfile
└── requirements.txt
```

### 11.2 Configuration and the connection (one client per process)

```python
# app/config.py
import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    mongo_uri: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    db_name: str = os.getenv("DB_NAME", "shop")
    tls_ca_file: str | None = os.getenv("MONGO_TLS_CA_FILE")        # set for DocumentDB
    docdb_secret_arn: str | None = os.getenv("DOCDB_SECRET_ARN")
    docdb_host: str | None = os.getenv("DOCDB_HOST")

settings = Settings()
```

```python
# app/db.py
import json
import boto3
from pymongo import MongoClient
from .config import settings

_client: MongoClient | None = None

def get_client() -> MongoClient:
    """Create the client ONCE per process (it holds the connection pool)."""
    global _client
    if _client is None:
        if settings.docdb_host:                       # DocumentDB mode
            secret = json.loads(boto3.client("secretsmanager")
                                .get_secret_value(SecretId=settings.docdb_secret_arn)["SecretString"])
            _client = MongoClient(
                host=settings.docdb_host, port=27017,
                username=secret["username"], password=secret["password"],
                tls=True, tlsCAFile=settings.tls_ca_file,
                replicaSet="rs0", readPreference="secondaryPreferred", retryWrites=False,
                maxPoolSize=50, minPoolSize=5,
                serverSelectionTimeoutMS=5000, connectTimeoutMS=5000, socketTimeoutMS=30000,
                tz_aware=True)
        else:                                          # local mode
            _client = MongoClient(settings.mongo_uri, tz_aware=True, serverSelectionTimeoutMS=5000)
    return _client

def get_db():
    return get_client()[settings.db_name]
```
**Never** create a new `MongoClient` per request: you'd exhaust connections. In AWS Lambda, create it *outside* the handler so warm invocations reuse it, and keep concurrency within the instance's connection limit.

### 11.3 Repository + service layers

```python
# app/repositories/orders.py
from bson import ObjectId
from pymongo.collection import Collection
from pymongo import ReturnDocument

class OrderRepository:
    def __init__(self, coll: Collection):
        self.coll = coll

    def ensure_indexes(self):
        self.coll.create_index([("customer_id", 1), ("placed_at", -1)])
        self.coll.create_index([("status", 1), ("placed_at", -1)])

    def insert(self, doc: dict) -> str:
        return str(self.coll.insert_one(doc).inserted_id)

    def get(self, order_id: str) -> dict | None:
        return self.coll.find_one({"_id": ObjectId(order_id)})

    def list_for_customer(self, customer_id: str, limit: int = 20, before_id: str | None = None):
        q = {"customer_id": ObjectId(customer_id)}
        if before_id:
            q["_id"] = {"$lt": ObjectId(before_id)}
        return list(self.coll.find(q).sort("_id", -1).limit(limit))

    def set_status(self, order_id: str, status: str, expected: str):
        """Optimistic state transition: only succeeds if the order is in the expected state."""
        return self.coll.find_one_and_update(
            {"_id": ObjectId(order_id), "status": expected},
            {"$set": {"status": status}},
            return_document=ReturnDocument.AFTER)
```

### 11.4 FastAPI service

```python
# app/main.py
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from pymongo.errors import PyMongoError, DuplicateKeyError
from .db import get_db
from .repositories.orders import OrderRepository

app = FastAPI(title="Shop API")
orders = OrderRepository(get_db().orders)

@app.on_event("startup")
def startup():
    orders.ensure_indexes()
    get_db().customers.create_index("email", unique=True)

class Line(BaseModel):
    sku: str
    qty: int = Field(gt=0, le=100)

class OrderIn(BaseModel):
    customer_id: str
    lines: list[Line] = Field(min_length=1, max_length=50)

def _oid(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(422, "invalid id")

def _out(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    doc["customer_id"] = str(doc["customer_id"])
    doc["total"] = str(doc["total"].to_decimal()) if "total" in doc else None
    return doc

@app.post("/orders", status_code=201)
def create_order(body: OrderIn):
    db = get_db()
    _oid(body.customer_id)
    lines, total = [], 0
    for l in body.lines:
        p = db.products.find_one_and_update(
            {"sku": l.sku, "stock": {"$gte": l.qty}}, {"$inc": {"stock": -l.qty}})
        if not p:
            raise HTTPException(409, f"insufficient stock for {l.sku}")
        lines.append({"sku": l.sku, "qty": l.qty, "unit_price": p["price"]})
        total += p["price"].to_decimal() * l.qty
    from bson.decimal128 import Decimal128
    oid = orders.insert({"customer_id": ObjectId(body.customer_id), "status": "new",
                         "placed_at": datetime.now(timezone.utc), "lines": lines,
                         "total": Decimal128(total)})
    return {"id": oid}

@app.get("/orders/{order_id}")
def read_order(order_id: str):
    _oid(order_id)
    doc = orders.get(order_id)
    if not doc:
        raise HTTPException(404, "not found")
    return _out(doc)

@app.get("/customers/{customer_id}/orders")
def customer_orders(customer_id: str, limit: int = Query(20, le=100), before_id: str | None = None):
    _oid(customer_id)
    return [_out(d) for d in orders.list_for_customer(customer_id, limit, before_id)]

@app.get("/health")
def health():
    try:
        get_db().command("ping")
        return {"ok": True}
    except PyMongoError:
        raise HTTPException(503, "database unavailable")
```
Run it: `uvicorn app.main:app --reload`, then open <http://localhost:8000/docs>.

Note that `create_order` above deducts stock line by line, so a failure on line 2 leaves line 1's stock deducted. That is acceptable only for a learning exercise. **Exercise:** fix it, first with a compensating update (put the stock back on failure), then with a transaction (section 8).

### 11.5 Handling failures (what mature apps do)

```python
import time
from pymongo.errors import AutoReconnect, NotPrimaryError, ServerSelectionTimeoutError

TRANSIENT = (AutoReconnect, NotPrimaryError, ServerSelectionTimeoutError)

def with_retry(fn, attempts=5, base=0.2):
    """Retry transient errors (e.g. during a DocumentDB failover) with exponential backoff."""
    for i in range(attempts):
        try:
            return fn()
        except TRANSIENT:
            if i == attempts - 1:
                raise
            time.sleep(base * (2 ** i))
```
Use this around idempotent operations, or make writes idempotent with a client-supplied key and a unique index so a retry can't double-create.

### 11.6 Testing

```python
# tests/test_orders.py — runs against a throwaway local database
import pytest
from pymongo import MongoClient
from app.repositories.orders import OrderRepository

@pytest.fixture
def repo():
    client = MongoClient("mongodb://localhost:27017")
    db = client["test_shop"]
    db.orders.drop()
    yield OrderRepository(db.orders)
    client.drop_database("test_shop")

def test_state_transition_is_guarded(repo):
    oid = repo.insert({"status": "new"})
    assert repo.set_status(oid, "paid", expected="new")["status"] == "paid"
    assert repo.set_status(oid, "shipped", expected="new") is None   # wrong expected state
```
Test against a real MongoDB (Docker, or `testcontainers`) rather than a fake; fakes hide index and query-semantics bugs. Run a nightly job of the same suite against a DocumentDB test cluster to catch compatibility drift.

### 11.7 Deployment checklist

- [ ] One `MongoClient` per process; pool sizes sized to `instances x maxPoolSize <= DB connection limit`.
- [ ] Credentials in Secrets Manager; the app's IAM role has `secretsmanager:GetSecretValue` only on that secret.
- [ ] App in the same VPC; the DocumentDB security group allows 27017 only from the app's security group.
- [ ] TLS on, CA bundle shipped in the image.
- [ ] Indexes created by a migration step, not at request time.
- [ ] Timeouts set (`serverSelectionTimeoutMS`, `socketTimeoutMS`, `maxTimeMS` on heavy queries).
- [ ] Retries with backoff around transient errors; health endpoint pings the DB.
- [ ] Alarms on CPU, connections, latency, replica lag; slow-query profiler on.
- [ ] Failover tested in staging.
- [ ] Restore drill performed and timed.

> **Lab 11:** Build the API above, point it at local MongoDB, then at DocumentDB (only environment variables change). Run a load test with `hey` or `locust`, and trigger a failover mid-test. Count errors and tune your retry settings.
> **Checkpoint 11:** Why create the client once? What makes a write safe to retry?

---

## 12. Performance, security and cost

### 12.1 Performance checklist

1. Every frequent query has an index that serves its filter **and** sort (check `explain`).
2. Project only the fields you need. Avoid huge result sets; paginate with keyset.
3. Avoid `$lookup` and giant `$unwind` on hot paths; denormalize or precompute instead.
4. Keep documents small and arrays bounded. Use buckets for time series.
5. Use `maxTimeMS` to bound runaway queries.
6. Route read-heavy, staleness-tolerant queries to replicas.
7. Remove unused indexes (`$indexStats`).
8. Batch writes with `bulk_write` / `insert_many`.

### 12.2 Security checklist

- Least-privilege users per application and per environment.
- TLS everywhere; never `tlsAllowInvalidCertificates` outside a throwaway lab.
- Cluster in private subnets, security groups scoped to the app tier.
- Encryption at rest (KMS), chosen at cluster creation.
- Secrets in Secrets Manager with rotation; nothing in code or git.
- Audit logs to CloudWatch for compliance.
- Validate all input; never build queries from untrusted JSON (NoSQL injection: a client-supplied `{"$ne": null}` as a password field bypasses naive checks). Coerce to the expected type.

```python
# NoSQL-injection-safe login lookup
def find_user(db, email: object):
    if not isinstance(email, str):
        raise ValueError("email must be a string")
    return db.users.find_one({"email": email})
```

### 12.3 Cost levers (DocumentDB)

- Right-size instances; start with `db.t4g.medium` for dev/test.
- Replicas for reads and HA only where you need them; dev does not need three.
- Stop dev clusters when idle; delete old manual snapshots.
- Watch storage growth and I/O; archive old data (TTL or export to S3).

---

## 13. Capstone projects

Pick **one**, finish it end to end, and write a README with your design decisions.

1. **E-commerce backend (recommended):** the Shop API from section 11 plus an admin reporting endpoint set using aggregations, transactional checkout, keyset pagination, and a nightly job that archives old orders.
2. **IoT telemetry store:** ingest simulated sensor data with the bucket pattern, TTL expiry, a dashboard query API, and change-stream alerts.
3. **Content platform:** posts, comments and tags with extended-reference denormalization, full-text search, and a trending query built on aggregation.

**Acceptance criteria for any capstone**
- [ ] Runs on local MongoDB **and** DocumentDB with only configuration changes.
- [ ] Schema, indexes and access patterns documented.
- [ ] `explain` evidence for the three hottest queries.
- [ ] Automated tests plus a seed script.
- [ ] Documented backup/restore procedure that you executed.
- [ ] A short runbook: connect, check health, fail over, restore.

---

## 14. Cheat sheets

### 14.1 mongosh

```javascript
show dbs; use shop; show collections
db.c.find(q, proj).sort({k:1}).limit(n)
db.c.insertOne({}) / insertMany([])
db.c.updateOne(q, {$set:{}}) / updateMany / replaceOne
db.c.deleteOne(q) / deleteMany(q)
db.c.createIndex({a:1,b:-1}, {unique:true})
db.c.getIndexes() / dropIndex("name")
db.c.find(q).explain("executionStats")
db.c.aggregate([ {$match:{}}, {$group:{_id:"$x", n:{$sum:1}}} ])
db.c.countDocuments(q) / estimatedDocumentCount()
```

### 14.2 Operators

| Query | Update | Aggregation accumulators |
|---|---|---|
| `$eq $ne $gt $gte $lt $lte $in $nin` | `$set $unset $inc $mul $rename` | `$sum $avg $min $max` |
| `$and $or $not $nor` | `$push $pull $addToSet $pop` | `$first $last $push $addToSet` |
| `$exists $type $regex` | `$currentDate $setOnInsert` | `$count` |
| `$all $elemMatch $size` | `$min $max` | |

### 14.3 PyMongo quick reference

```python
from pymongo import MongoClient, ASCENDING, DESCENDING, UpdateOne, InsertOne
coll.insert_one(d) / insert_many(ds, ordered=False)
coll.find(filter, projection).sort(k, DESCENDING).limit(n)
coll.update_one(f, {"$set": {...}}, upsert=True) / update_many
coll.find_one_and_update(f, u, return_document=ReturnDocument.AFTER)
coll.bulk_write([...], ordered=False)
coll.aggregate(pipeline, allowDiskUse=True)
coll.create_index([("a", ASCENDING)], unique=True)
with client.start_session() as s: s.with_transaction(callback)
```

### 14.4 AWS CLI (DocumentDB)

```bash
aws docdb describe-db-clusters / describe-db-instances
aws docdb create-db-cluster / create-db-instance / modify-db-cluster / modify-db-instance
aws docdb failover-db-cluster --db-cluster-identifier X
aws docdb create-db-cluster-snapshot / restore-db-cluster-from-snapshot / restore-db-cluster-to-point-in-time
aws docdb stop-db-cluster / start-db-cluster
aws docdb describe-db-cluster-parameters / modify-db-cluster-parameter-group
aws docdb delete-db-instance / delete-db-cluster
```

### 14.5 Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `ServerSelectionTimeoutError` to DocumentDB | Not in VPC, security group, or wrong endpoint | Test from EC2 in the VPC; allow 27017 from the app SG |
| TLS / certificate error | Missing or outdated CA bundle | Download `global-bundle.pem`; pass `tlsCAFile` |
| `Authentication failed` | Wrong user/db or SCRAM variant | Use master user to test; check `authSource` and mechanism |
| `Retryable writes are not supported` | Engine version without that feature | Add `retryWrites=false` |
| Too many connections | A new `MongoClient` per request, or oversized pools | One client per process; lower `maxPoolSize` |
| Slow query | Missing index, `COLLSCAN` | Check `explain`, add a compound index (ESR) |
| Aggregation stage or operator not supported | Engine version gap | Check the supported-API page; restructure pipeline or upgrade engine |
| `DocumentTooLarge` | Unbounded array | Remodel with references or buckets |
| App errors during failover | No retry logic | Add backoff retries; use cluster endpoint and `replicaSet=rs0` |

---

## 15. Resources and self-assessment

### 15.1 Official documentation

- MongoDB Manual: <https://www.mongodb.com/docs/manual/>
- MongoDB University (free courses): <https://learn.mongodb.com/>
- PyMongo docs: <https://pymongo.readthedocs.io/>
- Amazon DocumentDB Developer Guide: <https://docs.aws.amazon.com/documentdb/latest/developerguide/>
- DocumentDB supported APIs and functional differences: see the Developer Guide index
- AWS CLI `docdb` reference: <https://docs.aws.amazon.com/cli/latest/reference/docdb/>

### 15.2 Self-assessment (answer without notes)

**Fundamentals**
1. When do you pick a document store over a relational database, and when not?
2. What is the default `_id` type, and what does it encode?

**Modeling and indexes**
3. Give two cases where you'd reference rather than embed.
4. A query filters on `status`, sorts on `created_at`, and ranges on `amount`. Which compound index?
5. How do you prove a query is covered by an index?

**Python and application**
6. Why is `MongoClient` created once per process?
7. How do you make a retry safe for a write operation?
8. How do you avoid NoSQL injection in a login endpoint?

**Administration and DocumentDB**
9. List the steps to restore a deleted collection on DocumentDB.
10. What is the difference between the cluster endpoint and the reader endpoint?
11. How do you rotate the database credential without downtime?
12. Which CloudWatch metrics do you alarm on, and why?
13. Name three behaviors that differ between MongoDB and DocumentDB and how you would detect them before production.

If you can answer all 13 and complete your capstone with the acceptance criteria met, you have working mastery of this stack.

### 15.3 Suggested next steps

- Sharding concepts (MongoDB) and DocumentDB elastic clusters.
- Vector search and AI use cases (check current DocumentDB support).
- Data pipelines: DMS migrations, change streams to Kinesis/EventBridge, exports to S3 and Athena.
- Infrastructure as code: CloudFormation or Terraform for the cluster, parameter group, alarms.
