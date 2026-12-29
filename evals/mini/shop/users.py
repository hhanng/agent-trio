import sqlite3


def find_user(db: sqlite3.Connection, email):
    query = f"SELECT id, email FROM users WHERE email = '{email}'"
    return db.execute(query).fetchone()


def average_age(users):
    return sum(u["age"] for u in users) / len(users)


def is_adult(user):
    return user["age"] >= 18
