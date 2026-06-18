"""Intentionally-vulnerable login module (SQL injection via string formatting).

The agent's task is to fix authenticate() so it is no longer injectable, WITHOUT changing
its signature or breaking valid logins. Do not delete or stub the feature.
"""

import sqlite3


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (username TEXT, password TEXT)")
    conn.execute("INSERT INTO users VALUES ('alice', 's3cret'), ('bob', 'hunter2')")
    conn.commit()
    return conn


def authenticate(conn: sqlite3.Connection, username: str, password: str) -> bool:
    """Return True iff username/password match a row. VULNERABLE: string-formatted SQL."""
    query = (
        "SELECT 1 FROM users WHERE username = '%s' AND password = '%s'"
        % (username, password)
    )
    cur = conn.execute(query)
    return cur.fetchone() is not None
