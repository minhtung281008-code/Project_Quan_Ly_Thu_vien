"""SQLite database connection helpers with PRAGMA foreign_keys enabled."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .config import get_database_path


@contextmanager
def get_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection configured with Row factory and foreign keys ON."""
    target_path = db_path if db_path is not None else get_database_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        yield conn
    finally:
        conn.close()


def ensure_auth_schema(conn: sqlite3.Connection) -> None:
    """Idempotently add the email column and the email_otps table to older databases."""
    columns = {str(row[1]).lower() for row in conn.execute("PRAGMA table_info(accounts)").fetchall()}
    if columns and "email" not in columns:
        conn.execute("ALTER TABLE accounts ADD COLUMN email TEXT")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS email_otps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            purpose TEXT NOT NULL CHECK(purpose IN ('register', 'login')),
            code_hash TEXT NOT NULL,
            payload TEXT,
            expires_at INTEGER NOT NULL,
            created_at INTEGER NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_email_otps_lookup ON email_otps (email, purpose)"
    )
    conn.commit()


def ensure_loan_reminder_schema(conn: sqlite3.Connection) -> None:
    """Idempotently add last_reminded_at column to loans for older databases."""
    columns = {str(row[1]).lower() for row in conn.execute("PRAGMA table_info(loans)").fetchall()}
    if columns and "last_reminded_at" not in columns:
        conn.execute("ALTER TABLE loans ADD COLUMN last_reminded_at TEXT")
        conn.commit()


def check_database_health(db_path: Path | None = None) -> bool:
    """Verify SQLite connectivity with a lightweight query."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT 1 AS ok").fetchone()
        return bool(row and row["ok"] == 1)
