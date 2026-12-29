"""Database connection helpers supporting local SQLite and Vercel PostgreSQL (DATABASE_URL)."""

from __future__ import annotations

import hashlib
import os
import re
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .config import get_database_path, get_database_url

_AUTH_SCHEMA_VERIFIED: set[tuple[str, int, int]] = set()
_LOAN_REMINDER_VERIFIED: set[tuple[str, int, int]] = set()
_PG_SCHEMA_VERIFIED: set[str] = set()

_VN_LOWER_RE = re.compile(r"\bvn_lower\s*\(", re.IGNORECASE)
_MIN_AVAIL_RE = re.compile(r"\bMIN\s*\(\s*total\s*,\s*available\s*\+\s*1\s*\)", re.IGNORECASE)
_INSERT_ID_RE = re.compile(
    r"^\s*INSERT\s+INTO\s+(?:accounts|email_otps)\s*\(",
    re.IGNORECASE,
)
_RETURNING_RE = re.compile(r"\bRETURNING\b", re.IGNORECASE)


class _CompatRow(dict[str, Any]):
    """Dictionary row supporting both column-name lookup (row['col']) and positional access (row[0])."""

    def __init__(self, data: dict[str, Any]) -> None:
        super().__init__(data)
        self._values: tuple[Any, ...] = tuple(data.values())

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(key)


def _wrap_row(row: Any) -> _CompatRow | None:
    if row is None:
        return None
    if isinstance(row, _CompatRow):
        return row
    if isinstance(row, dict):
        return _CompatRow(row)
    return row


def _translate_segment(segment: str) -> str:
    """Translate a non-quoted SQL fragment from SQLite syntax to PostgreSQL syntax."""
    out = _VN_LOWER_RE.sub("LOWER(", segment)
    out = _MIN_AVAIL_RE.sub("LEAST(total, available + 1)", out)
    out = out.replace("%", "%%")
    out = out.replace("?", "%s")
    return out


def _translate_sql_to_postgres(sql: str, *, allow_returning_id: bool = True) -> tuple[str | None, bool, bool]:
    """Translate a SQLite query to PostgreSQL.

    Returns (pg_sql_or_none_if_noop, is_begin, wants_returning_id).
    """
    stripped = sql.strip()
    upper = stripped.upper()
    if not stripped or upper.startswith("PRAGMA"):
        return None, False, False
    if upper.rstrip(";") in ("BEGIN IMMEDIATE", "BEGIN EXCLUSIVE", "BEGIN"):
        return "BEGIN", True, False

    # Walk single-quoted string literals so ? and identifiers inside quotes are preserved verbatim.
    parts: list[str] = []
    i = 0
    n = len(sql)
    in_quote = False
    seg_start = 0
    while i < n:
        ch = sql[i]
        if in_quote:
            if ch == "'":
                if i + 1 < n and sql[i + 1] == "'":
                    i += 2
                    continue
                parts.append(sql[seg_start : i + 1].replace("%", "%%"))
                seg_start = i + 1
                in_quote = False
        else:
            if ch == "'":
                parts.append(_translate_segment(sql[seg_start:i]))
                seg_start = i
                in_quote = True
        i += 1
    if in_quote:
        parts.append(sql[seg_start:].replace("%", "%%"))
    else:
        parts.append(_translate_segment(sql[seg_start:]))

    pg_sql = "".join(parts).strip()
    wants_returning = False
    if allow_returning_id and _INSERT_ID_RE.match(pg_sql) and not _RETURNING_RE.search(pg_sql):
        pg_sql = pg_sql.rstrip(";") + " RETURNING id"
        wants_returning = True
    return pg_sql, False, wants_returning


class _PgCursorWrapper:
    """SQLite-cursor-compatible wrapper around a psycopg cursor."""

    def __init__(self, cursor: Any | None, *, lastrowid: int | None = None, rowcount: int = 0) -> None:
        self._cursor = cursor
        self.lastrowid = lastrowid
        self._override_rowcount = rowcount if cursor is None else None

    @property
    def rowcount(self) -> int:
        if self._override_rowcount is not None:
            return self._override_rowcount
        return int(getattr(self._cursor, "rowcount", 0))

    def fetchone(self) -> _CompatRow | None:
        if self._cursor is None:
            return None
        return _wrap_row(self._cursor.fetchone())

    def fetchall(self) -> list[_CompatRow]:
        if self._cursor is None:
            return []
        return [_wrap_row(r) for r in self._cursor.fetchall()]  # type: ignore[misc]


class _PgConnectionWrapper:
    """SQLite-connection-compatible wrapper around a psycopg PostgreSQL connection."""

    def __init__(self, raw_conn: Any, integrity_error_cls: type[BaseException]) -> None:
        self._conn = raw_conn
        self._integrity_error_cls = integrity_error_cls

    @property
    def in_transaction(self) -> bool:
        try:
            # psycopg3 TransactionStatus.IDLE == 0
            return int(self._conn.info.transaction_status) != 0
        except Exception:
            return False

    def execute(self, sql: str, params: Sequence[Any] = ()) -> _PgCursorWrapper:
        pg_sql, is_begin, wants_returning = _translate_sql_to_postgres(sql, allow_returning_id=True)
        if pg_sql is None:
            return _PgCursorWrapper(None)
        try:
            if is_begin:
                if self.in_transaction:
                    self._conn.commit()
                cur = self._conn.execute("BEGIN")
                return _PgCursorWrapper(cur)
            cur = self._conn.execute(pg_sql, params or None)
            lastrowid: int | None = None
            if wants_returning:
                row = cur.fetchone()
                if row is not None:
                    lastrowid = int(row["id"] if isinstance(row, dict) else row[0])
            return _PgCursorWrapper(cur, lastrowid=lastrowid)
        except self._integrity_error_cls as exc:
            raise sqlite3.IntegrityError(str(exc)) from exc

    def executemany(self, sql: str, seq_of_params: Sequence[Sequence[Any]]) -> _PgCursorWrapper:
        pg_sql, is_begin, _ = _translate_sql_to_postgres(sql, allow_returning_id=False)
        if pg_sql is None or is_begin:
            return _PgCursorWrapper(None)
        try:
            cur = self._conn.cursor()
            cur.executemany(pg_sql, seq_of_params)
            return _PgCursorWrapper(cur)
        except self._integrity_error_cls as exc:
            raise sqlite3.IntegrityError(str(exc)) from exc

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()


def is_postgres_conn(conn: Any) -> bool:
    """Return True when conn is backed by PostgreSQL."""
    return isinstance(conn, _PgConnectionWrapper)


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
def get_connection(db_path: Path | None = None) -> Iterator[Any]:
    """Yield a PostgreSQL connection (when DATABASE_URL is active) or SQLite connection."""
    pg_url = None if db_path is not None else get_database_url()
    if pg_url:
        import psycopg  # type: ignore[import-not-found]
        from psycopg.rows import dict_row  # type: ignore[import-not-found]

        raw_conn = psycopg.connect(
            pg_url,
            autocommit=False,
            row_factory=dict_row,
            connect_timeout=10,
        )
        wrapper = _PgConnectionWrapper(raw_conn, psycopg.IntegrityError)
        try:
            yield wrapper
        finally:
            try:
                if wrapper.in_transaction:
                    wrapper.rollback()
            finally:
                wrapper.close()
        return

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


def _pg_url_cache_key() -> str:
    url = get_database_url() or ""
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]


def ensure_auth_schema(conn: Any) -> None:
    """Idempotently add auth columns and OTP/rate-limit tables to older databases."""
    if is_postgres_conn(conn):
        pg_key = _pg_url_cache_key()
        if pg_key in _PG_SCHEMA_VERIFIED:
            return
        conn.execute("ALTER TABLE IF EXISTS accounts ADD COLUMN IF NOT EXISTS email TEXT")
        conn.execute(
            "ALTER TABLE IF EXISTS accounts ADD COLUMN IF NOT EXISTS token_version INTEGER NOT NULL DEFAULT 0"
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS email_otps (
                id SERIAL PRIMARY KEY,
                email TEXT NOT NULL,
                purpose TEXT NOT NULL CHECK(purpose IN ('register', 'login')),
                code_hash TEXT NOT NULL,
                payload TEXT,
                expires_at BIGINT NOT NULL,
                created_at BIGINT NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_email_otps_lookup ON email_otps (email, purpose)"
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS otp_rate_limits (
                email TEXT NOT NULL,
                purpose TEXT NOT NULL CHECK(purpose IN ('register', 'login')),
                last_sent_at BIGINT NOT NULL,
                PRIMARY KEY (email, purpose)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS auth_rate_limits (
                bucket_key TEXT PRIMARY KEY,
                count INTEGER NOT NULL,
                window_start BIGINT NOT NULL
            )
            """
        )
        conn.commit()
        _PG_SCHEMA_VERIFIED.add(pg_key)
        return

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


def ensure_loan_reminder_schema(conn: Any) -> None:
    """Idempotently add last_reminded_at column to loans for older databases."""
    if is_postgres_conn(conn):
        pg_key = f"loan:{_pg_url_cache_key()}"
        if pg_key in _PG_SCHEMA_VERIFIED:
            return
        conn.execute("ALTER TABLE IF EXISTS loans ADD COLUMN IF NOT EXISTS last_reminded_at TEXT")
        conn.commit()
        _PG_SCHEMA_VERIFIED.add(pg_key)
        return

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
    """Verify database connectivity with a lightweight query."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT 1 AS ok").fetchone()
        return bool(row and row["ok"] == 1)
