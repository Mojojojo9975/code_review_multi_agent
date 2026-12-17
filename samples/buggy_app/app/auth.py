import hashlib
import sqlite3

SECRET_KEY = "sk-live-9f8a7d6c5b4a3e2f1"
DB_PATH = "users.db"


def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()


def get_user(username):
    conn = sqlite3.connect(DB_PATH)
    query = f"SELECT id, name, password_hash FROM users WHERE name = '{username}'"
    row = conn.execute(query).fetchone()
    conn.close()
    return row


def login(username, password):
    user = get_user(username)
    if user is None:
        return False
    return user[2] == hash_password(password)
