"""Accounts, roles and per-user review history in SQLite. Passwords are hashed with Argon2."""
import json
import os
import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash("unused-placeholder")  # keeps timing similar for unknown emails
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
  password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user', active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP, last_login TEXT,
  failed INTEGER NOT NULL DEFAULT 0, locked_until REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
  filename TEXT, result TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
"""


@contextmanager
def db():
    path = Path(os.getenv("APP_DB") or Path(__file__).resolve().parents[2] / "data" / "app.db")
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    try:
        con.executescript(SCHEMA)
        with con:
            yield con
    finally:
        con.close()


def _public(row):
    return {k: row[k] for k in ("id", "email", "name", "role", "active")}


def _validate(email, name, password):
    email, name = email.strip().lower(), name.strip()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Enter a valid email address.")
    if not name:
        raise ValueError("Enter your name.")
    if len(password) < 10:
        raise ValueError("Use a password of at least 10 characters.")
    return email, name


def create_user(email, name, password):
    email, name = _validate(email, name, password)
    try:
        with db() as con:
            con.execute("INSERT INTO users(email,name,password) VALUES(?,?,?)",
                        (email, name, hasher.hash(password)))
    except sqlite3.IntegrityError:
        raise ValueError("An account with this email already exists.") from None


def make_admin(email, name, password):
    """Create an admin, or promote an existing account. Only create_admin.py calls this."""
    email, name = _validate(email, name, password)
    with db() as con:
        con.execute("INSERT INTO users(email,name,password,role) VALUES(?,?,?,'admin') ON CONFLICT(email) "
                    "DO UPDATE SET name=excluded.name, password=excluded.password, role='admin', active=1",
                    (email, name, hasher.hash(password)))


def authenticate(email, password):
    user = None
    with db() as con:
        row = con.execute("SELECT * FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
        try:
            hasher.verify(row["password"] if row else DUMMY_HASH, password)
            matches = row is not None
        except (VerificationError, InvalidHashError):
            matches = False
        if row and row["locked_until"] <= time.time():
            if matches and row["active"]:
                con.execute("UPDATE users SET failed=0, last_login=CURRENT_TIMESTAMP WHERE id=?", (row["id"],))
                user = _public(row)
            elif not matches:  # five wrong passwords lock the account for 15 minutes
                failed = row["failed"] + 1
                con.execute("UPDATE users SET failed=?, locked_until=? WHERE id=?",
                            (failed % 5, time.time() + 900 if failed >= 5 else 0, row["id"]))
    if user is None:
        raise ValueError("Sign-in failed. Check your email and password, or try again in 15 minutes.")
    return user


def get_user(user_id):
    with db() as con:
        row = con.execute("SELECT * FROM users WHERE id=? AND active=1", (user_id,)).fetchone()
    return _public(row) if row else None


def list_users():
    with db() as con:
        rows = con.execute("SELECT u.id,u.email,u.name,u.role,u.active,u.created_at,u.last_login,"
                           "COUNT(r.id) AS reviews FROM users u LEFT JOIN reviews r ON r.user_id=u.id "
                           "GROUP BY u.id ORDER BY u.id").fetchall()
    return [dict(r) for r in rows]


def set_active(user_id, active):
    with db() as con:
        con.execute("UPDATE users SET active=? WHERE id=? AND role!='admin'", (int(active), user_id))


def save_review(user_id, filename, result):
    with db() as con:
        return con.execute("INSERT INTO reviews(user_id,filename,result) VALUES(?,?,?)",
                           (user_id, filename, json.dumps(result))).lastrowid


def list_reviews(user_id):
    with db() as con:
        rows = con.execute("SELECT * FROM reviews WHERE user_id=? ORDER BY id DESC", (user_id,)).fetchall()
    return [{**dict(r), "result": json.loads(r["result"])} for r in rows]
