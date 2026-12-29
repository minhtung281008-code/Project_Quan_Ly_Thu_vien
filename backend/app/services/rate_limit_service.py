"""SQLite-backed atomic fixed-window rate limiter for auth and OTP endpoints."""

from __future__ import annotations

import time
from pathlib import Path

from ..db import ensure_auth_schema, get_connection


class RateLimitExceededError(Exception):
    """Raised when a caller exceeds the allowed request or failure threshold."""

    def __init__(self, retry_after: int, message: str | None = None) -> None:
        wait = max(1, int(retry_after))
        super().__init__(
            message or f"Quá nhiều yêu cầu. Vui lòng thử lại sau {wait} giây."
        )
        self.retry_after = wait


def check_and_increment(
    bucket_key: str,
    *,
    max_requests: int,
    window_seconds: int,
    db_path: Path | None = None,
) -> None:
    """Atomically increment a fixed-window bucket and reject once max_requests is exceeded."""
    now = int(time.time())
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute(
                "SELECT count, window_start FROM auth_rate_limits WHERE bucket_key = ?",
                (bucket_key,),
            ).fetchone()
            prune_cutoff = now - max(window_seconds * 2, 86400)
            conn.execute(
                "DELETE FROM auth_rate_limits WHERE window_start <= ?",
                (prune_cutoff,),
            )
            if row is None or now - int(row["window_start"]) >= window_seconds:
                conn.execute(
                    "INSERT INTO auth_rate_limits (bucket_key, count, window_start) "
                    "VALUES (?, 1, ?) "
                    "ON CONFLICT(bucket_key) DO UPDATE SET count = 1, window_start = excluded.window_start",
                    (bucket_key, now),
                )
                conn.commit()
                return

            current_count = int(row["count"])
            window_start = int(row["window_start"])
            if current_count >= max_requests:
                retry_after = max(1, window_seconds - (now - window_start))
                conn.rollback()
                raise RateLimitExceededError(retry_after)

            conn.execute(
                "UPDATE auth_rate_limits SET count = count + 1 WHERE bucket_key = ?",
                (bucket_key,),
            )
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise


def check_locked(
    bucket_key: str,
    *,
    max_failures: int,
    window_seconds: int,
    db_path: Path | None = None,
) -> None:
    """Raise RateLimitExceededError if a failure bucket is currently locked."""
    now = int(time.time())
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        row = conn.execute(
            "SELECT count, window_start FROM auth_rate_limits WHERE bucket_key = ?",
            (bucket_key,),
        ).fetchone()
    if row is None:
        return
    elapsed = now - int(row["window_start"])
    if elapsed >= window_seconds:
        return
    if int(row["count"]) >= max_failures:
        raise RateLimitExceededError(
            max(1, window_seconds - elapsed),
            message=f"Tài khoản tạm khóa do đăng nhập sai quá nhiều lần. Vui lòng thử lại sau {max(1, window_seconds - elapsed)} giây.",
        )


def record_failure(
    bucket_key: str,
    *,
    max_failures: int,
    window_seconds: int,
    db_path: Path | None = None,
) -> None:
    """Atomically increment a failed-attempt bucket without deleting active windows."""
    now = int(time.time())
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute(
                "SELECT count, window_start FROM auth_rate_limits WHERE bucket_key = ?",
                (bucket_key,),
            ).fetchone()
            prune_cutoff = now - max(window_seconds * 2, 86400)
            conn.execute(
                "DELETE FROM auth_rate_limits WHERE window_start <= ?",
                (prune_cutoff,),
            )
            if row is None or now - int(row["window_start"]) >= window_seconds:
                conn.execute(
                    "INSERT INTO auth_rate_limits (bucket_key, count, window_start) "
                    "VALUES (?, 1, ?) "
                    "ON CONFLICT(bucket_key) DO UPDATE SET count = 1, window_start = excluded.window_start",
                    (bucket_key, now),
                )
            else:
                new_count = min(int(row["count"]) + 1, max_failures + 1)
                conn.execute(
                    "UPDATE auth_rate_limits SET count = ? WHERE bucket_key = ?",
                    (new_count, bucket_key),
                )
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise


def reset_bucket(bucket_key: str, *, db_path: Path | None = None) -> None:
    """Clear a rate-limit bucket (e.g. after a successful login)."""
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        conn.execute("DELETE FROM auth_rate_limits WHERE bucket_key = ?", (bucket_key,))
        conn.commit()
