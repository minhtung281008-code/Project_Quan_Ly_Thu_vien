"""SQLite database connection helpers with PRAGMA foreign_keys enabled."""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .config import get_database_path

_AUTH_SCHEMA_VERIFIED: set[tuple[str, int, int]] = set()
_LOAN_REMINDER_VERIFIED: set[tuple[str, int, int]] = set()


def _db_cache_key(conn: sqlite3.Connection) -> tuple[str, int, int] | None:
    row = conn.execute("PRAGMA database_list").fetchone()
    if row is None or not row[2]:
        return None
    db_file = str(row[2])
    try:
        st = os.stat(db_file)
    except OSError:
        return None
    return (db_file, st.st_ino, getattr(st, "st_ctime_ns", 0))


@contextmanager
def get_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection configured with Row factory and foreign keys ON."""
    target_path = db_path if db_path is not None else get_database_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    conn.create_function(
        "vn_lower",
        1,
        lambda s: s.casefold() if isinstance(s, str) else s,
    )
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        try:
            conn.execute("PRAGMA journal_mode = WAL;")
        except sqlite3.OperationalError:
            pass
        yield conn
    finally:
        conn.close()


def ensure_auth_schema(conn: sqlite3.Connection) -> None:
    """Idempotently add auth columns and OTP/rate-limit tables to older databases."""
    cache_key = _db_cache_key(conn)
    if cache_key is not None and cache_key in _AUTH_SCHEMA_VERIFIED:
        return

    changed = False
    columns = {str(row[1]).lower() for row in conn.execute("PRAGMA table_info(accounts)").fetchall()}
    if columns and "email" not in columns:
        conn.execute("ALTER TABLE accounts ADD COLUMN email TEXT")
        changed = True
    if columns and "token_version" not in columns:
        conn.execute("ALTER TABLE accounts ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0")
        changed = True

    existing_objects = {
        str(row[0]).lower()
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'index')"
        ).fetchall()
    }
    if "email_otps" not in existing_objects:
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
        changed = True
    if "idx_email_otps_lookup" not in existing_objects:
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_email_otps_lookup ON email_otps (email, purpose)"
        )
        changed = True
    if "otp_rate_limits" not in existing_objects:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS otp_rate_limits (
                email TEXT NOT NULL,
                purpose TEXT NOT NULL CHECK(purpose IN ('register', 'login')),
                last_sent_at INTEGER NOT NULL,
                PRIMARY KEY (email, purpose)
            )
            """
        )
        changed = True
    if "auth_rate_limits" not in existing_objects:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS auth_rate_limits (
                bucket_key TEXT PRIMARY KEY,
                count INTEGER NOT NULL,
                window_start INTEGER NOT NULL
            )
            """
        )
        changed = True

    if changed:
        conn.commit()

    if cache_key is not None:
        _AUTH_SCHEMA_VERIFIED.add(cache_key)


def ensure_loan_reminder_schema(conn: sqlite3.Connection) -> None:
    """Idempotently add last_reminded_at column to loans for older databases."""
    cache_key = _db_cache_key(conn)
    if cache_key is not None and cache_key in _LOAN_REMINDER_VERIFIED:
        return
    columns = {str(row[1]).lower() for row in conn.execute("PRAGMA table_info(loans)").fetchall()}
    if columns and "last_reminded_at" not in columns:
        conn.execute("ALTER TABLE loans ADD COLUMN last_reminded_at TEXT")
        conn.commit()
    if cache_key is not None:
        _LOAN_REMINDER_VERIFIED.add(cache_key)


def check_database_health(db_path: Path | None = None) -> bool:
    """Verify SQLite connectivity with a lightweight query."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT 1 AS ok").fetchone()
        return bool(row and row["ok"] == 1)
