"""
=============================================================
  FILE 1: backend/database.py
  PURPOSE: SQLite database — table creation & query helpers
=============================================================
  TABLES
  ------
  users            – accounts with persistent auth tokens
  study_plans      – subject plans per user
  tasks            – individual tasks inside a plan
  study_sessions   – logged study time blocks
  ai_messages      – AI chat history per user
=============================================================
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "study_planner.db")


def get_conn():
    """Open and return a SQLite connection with row-as-dict support."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Create all tables if they don't already exist. Safe to call on every startup."""
    conn = get_conn()
    c = conn.cursor()

    # users
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            email       TEXT    NOT NULL UNIQUE,
            password    TEXT    NOT NULL,
            auth_token  TEXT    UNIQUE,
            created_at  TEXT    DEFAULT (datetime('now')),
            last_login  TEXT
        )
    """)

    # study_plans
    c.execute("""
        CREATE TABLE IF NOT EXISTS study_plans (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL,
            title        TEXT    NOT NULL,
            subject      TEXT    NOT NULL,
            goal         TEXT    DEFAULT '',
            exam_date    TEXT    DEFAULT '',
            total_hours  INTEGER DEFAULT 0,
            status       TEXT    DEFAULT 'active',
            created_at   TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # tasks
    c.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id     INTEGER NOT NULL,
            user_id     INTEGER NOT NULL,
            title       TEXT    NOT NULL,
            description TEXT    DEFAULT '',
            due_date    TEXT    DEFAULT '',
            priority    TEXT    DEFAULT 'medium',
            status      TEXT    DEFAULT 'pending',
            created_at  TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (plan_id) REFERENCES study_plans(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # study_sessions
    c.execute("""
        CREATE TABLE IF NOT EXISTS study_sessions (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id   INTEGER NOT NULL,
            plan_id   INTEGER,
            subject   TEXT    NOT NULL,
            duration  INTEGER NOT NULL,
            notes     TEXT    DEFAULT '',
            date      TEXT    DEFAULT (date('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # ai_messages
    c.execute("""
        CREATE TABLE IF NOT EXISTS ai_messages (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            role       TEXT    NOT NULL,
            content    TEXT    NOT NULL,
            created_at TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()
    print("Database ready:", DB_PATH)


def fetchone(query, params=()):
    conn = get_conn()
    row  = conn.execute(query, params).fetchone()
    conn.close()
    return dict(row) if row else None


def fetchall(query, params=()):
    conn = get_conn()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def execute(query, params=()):
    conn   = get_conn()
    cursor = conn.execute(query, params)
    conn.commit()
    lastid = cursor.lastrowid
    conn.close()
    return lastid


if __name__ == "__main__":
    init_db()
