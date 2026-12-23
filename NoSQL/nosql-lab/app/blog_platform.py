'''
use blog

db.createCollection("users")
db.createCollection("posts")
db.createCollection("comments")
db.createCollection("likes")

// db.users
{
  _id: ObjectId,
  name: str,
  created_at: date
}

// db.posts
{
  _id: ObjectId,
  user_id: ObjectId,        // references users._id
  user_name: str,           // copied from users
  title: str,
  description: str,
  tags: [str],
  comments_count: int,
  likes_count: int,
  recent_comments: [        // optional: latest 3 only
    { comment_id: ObjectId, user_name: str, description: str, created_at: date }
  ],
  created_at: date
}

// db.comments
{
  _id: ObjectId,
  post_id: ObjectId,        // references posts._id
  user_id: ObjectId,        // references users._id
  user_name: str,           // copied from users
  parent_comment_id: ObjectId,  // optional: only for replies
  description: str,
  created_at: date
}

// db.likes
{
  _id: ObjectId,
  post_id: ObjectId,        // references posts._id
  user_id: ObjectId,        // references users._id
  created_at: date
}

// one like per user per post
db.likes.createIndex({ post_id: 1, user_id: 1 }, { unique: true })

'''

import random
from datetime import datetime, timedelta, timezone

from faker import Faker
from pymongo import ASCENDING, DESCENDING, MongoClient

TAGS = ["python", "mongodb", "aws", "devops", "travel", "food", "books", "sports"]


def random_date_after(start, now):
    """Random moment between start and now."""
    return start + timedelta(seconds=random.uniform(0, (now - start).total_seconds()))


def seedblog(n_users=25, n_posts=50, n_comments=100, n_likes=100, uri="mongodb://localhost:27017"):
    if n_likes > n_users * n_posts:
        raise ValueError("n_likes cannot exceed n_users * n_posts (one like per user per post)")

    fake = Faker()
    now = datetime.now(timezone.utc)

    with MongoClient(uri) as client:
        db = client["blog"]

        # Start clean. drop() also removes indexes, so create them again.
        for name in ("users", "posts", "comments", "likes"):
            db[name].drop()
        db.likes.create_index([("post_id", ASCENDING), ("user_id", ASCENDING)], unique=True)
        db.posts.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
        db.comments.create_index([("post_id", ASCENDING), ("created_at", DESCENDING)])

        users = [{
            "name": fake.name(),
            "created_at": now - timedelta(days=random.randint(1, 30)),
        } for _ in range(n_users)]
        db.users.insert_many(users)  # adds _id to each dict in place

        posts = []
        for _ in range(n_posts):
            author = random.choice(users)
            posts.append({
                "user_id": author["_id"],
                "user_name": author["name"],
                "title": fake.catch_phrase(),
                "description": fake.paragraph(),
                "tags": random.sample(TAGS, k=random.randint(0, 3)),
                "comments_count": 0,
                "likes_count": 0,
                "recent_comments": [],
                "created_at": random_date_after(author["created_at"], now),
            })
        db.posts.insert_many(posts)

        comments = []
        for _ in range(n_comments):
            post = random.choice(posts)
            commenter = random.choice(users)
            comments.append({
                "post_id": post["_id"],
                "user_id": commenter["_id"],
                "user_name": commenter["name"],
                "description": fake.sentence(),
                "created_at": random_date_after(max(post["created_at"], commenter["created_at"]), now),
            })
        db.comments.insert_many(comments)

        # Sampling without replacement means a (post, user) pair never repeats.
        likes = []
        for n in random.sample(range(n_posts * n_users), k=n_likes):
            post, liker = posts[n // n_users], users[n % n_users]
            likes.append({
                "post_id": post["_id"],
                "user_id": liker["_id"],
                "created_at": random_date_after(max(post["created_at"], liker["created_at"]), now),
            })
        db.likes.insert_many(likes)

        # Fill in the denormalised fields from the real comments and likes.
        for post in posts:
            latest = db.comments.find({"post_id": post["_id"]}).sort("created_at", DESCENDING).limit(3)
            db.posts.update_one({"_id": post["_id"]}, {"$set": {
                "comments_count": db.comments.count_documents({"post_id": post["_id"]}),
                "likes_count": db.likes.count_documents({"post_id": post["_id"]}),
                "recent_comments": [{
                    "comment_id": c["_id"],
                    "user_name": c["user_name"],
                    "description": c["description"],
                    "created_at": c["created_at"],
                } for c in latest],
            }})

        print({c: db[c].count_documents({}) for c in ("users", "posts", "comments", "likes")})


if __name__ == "__main__":
    seedblog()
