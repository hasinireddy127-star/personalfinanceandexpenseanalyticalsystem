"""database.py - SQLite helpers: connection, table creation and optional demo data."""
import os
import sqlite3
from datetime import date, timedelta

# Database file sits next to this script, so it works from any folder (e.g. Replit)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "finance.db")
DEMO_TAG = "[Demo Data]"  # every demo transaction description starts with this


def get_db():
    """Open a connection. Rows behave like dictionaries; foreign keys are enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the users and transactions tables if they do not exist yet."""
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            email      TEXT UNIQUE NOT NULL,
            password   TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            type        TEXT NOT NULL,
            category    TEXT NOT NULL,
            amount      REAL NOT NULL,
            date        TEXT NOT NULL,
            description TEXT,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        );
    """)
    conn.commit()
    conn.close()


def add_demo_data(user_id):
    """Optional: insert labelled demo transactions for the last 4 months."""
    today = date.today().replace(day=15)
    rows = []
    for i in range(4):
        d = (today - timedelta(days=30 * i)).isoformat()
        rows += [
            ("income", "Salary", 50000, d, "Monthly salary"),
            ("income", "Freelance", 6000 + i * 500, d, "Freelance project"),
            ("expense", "Rent", 12000, d, "House rent"),
            ("expense", "Food", 6500 - i * 300, d, "Groceries and dining"),
            ("expense", "Transportation", 2500, d, "Fuel and metro"),
            ("expense", "Bills", 3200, d, "Electricity and internet"),
            ("expense", "Shopping", 3000 + i * 400, d, "Clothes and gadgets"),
            ("expense", "Entertainment", 1500, d, "Movies and subscriptions"),
        ]
    conn = get_db()
    conn.executemany(
        "INSERT INTO transactions (user_id, type, category, amount, date, description) VALUES (?,?,?,?,?,?)",
        [(user_id, t, c, a, d, f"{DEMO_TAG} {desc}") for t, c, a, d, desc in rows],
    )
    conn.commit()
    conn.close()


def remove_demo_data(user_id):
    """Delete only this user's demo transactions."""
    conn = get_db()
    conn.execute("DELETE FROM transactions WHERE user_id = ? AND description LIKE ?",
                 (user_id, DEMO_TAG + "%"))
    conn.commit()
    conn.close()
