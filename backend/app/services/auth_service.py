"""Pure Python business logic for authentication, password hashing, and registration."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import sqlite3
from pathlib import Path
from typing import Literal, cast

from ..db import ensure_auth_schema, get_connection
from ..schemas.auth import AuthUserOut, RegisterRequest

PBKDF2_ALGORITHM = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 600_000
_MEMBER_ID_PATTERN = re.compile(r"^DG(\d+)$", re.IGNORECASE)


def hash_password(password: str, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Hash a plaintext password using PBKDF2-SHA256 matching init_db.py format."""
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        iterations,
    ).hex()
    return f"{PBKDF2_ALGORITHM}${iterations}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-SHA256 hash."""
    if not stored_hash or "$" not in stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 4:
        return False
    algorithm, iterations_raw, salt, expected_digest = parts
    if algorithm != PBKDF2_ALGORITHM:
        return False
    try:
        iterations = int(iterations_raw)
        salt_bytes = bytes.fromhex(salt)
    except ValueError:
        return False
    if iterations <= 0:
        return False

    computed_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_bytes,
        iterations,
    ).hex()
    return hmac.compare_digest(computed_digest, expected_digest)


_DUMMY_PASSWORD_HASH = hash_password("libraflow-dummy-timing-equalizer")


def _row_to_auth_user(row: sqlite3.Row) -> AuthUserOut:
    role_value = cast(Literal["librarian", "reader"], str(row["role"]))
    member_id = str(row["member_id"]) if row["member_id"] is not None else None
    created_at = str(row["created_at"]) if row["created_at"] is not None else None
    return AuthUserOut(
        id=int(row["id"]),
        username=str(row["username"]),
        full_name=str(row["full_name"]),
        role=role_value,
        member_id=member_id,
        created_at=created_at,
    )


def _generate_next_member_id(conn: sqlite3.Connection) -> str:
    """Generate the next sequential member_id (DG001, DG002, ...)."""
    rows = conn.execute("SELECT member_id FROM members").fetchall()
    max_num = 0
    existing_ids: set[str] = set()
    for row in rows:
        mid = str(row["member_id"])
        existing_ids.add(mid.upper())
        match = _MEMBER_ID_PATTERN.match(mid)
        if match:
            max_num = max(max_num, int(match.group(1)))

    next_num = max_num + 1
    while True:
        candidate = f"DG{next_num:03d}"
        if candidate.upper() not in existing_ids:
            return candidate
        next_num += 1


def register_reader(
    payload: RegisterRequest,
    *,
    db_path: Path | None = None,
) -> AuthUserOut:
    """Register a new reader account and create its linked members record."""
    username = payload.username.strip()
    full_name = payload.full_name.strip()
    contact = payload.contact.strip()
    password = payload.password

    if len(username) < 3:
        raise ValueError("Tên đăng nhập phải có ít nhất 3 ký tự.")
    if any(ch.isspace() for ch in username):
        raise ValueError("Tên đăng nhập không được chứa khoảng trắng.")
    if "@" in username:
        raise ValueError("Tên đăng nhập không được chứa ký tự '@'.")
    if len(password) < 6:
        raise ValueError("Mật khẩu phải có ít nhất 6 ký tự.")
    if not full_name:
        raise ValueError("Họ tên không được để trống.")
    if not contact:
        raise ValueError("Thông tin liên hệ không được để trống.")

    password_hash = hash_password(password)

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            existing = conn.execute(
                "SELECT id FROM accounts WHERE LOWER(username) = LOWER(?)",
                (username,),
            ).fetchone()
            if existing is not None:
                raise ValueError(f"Tên đăng nhập '{username}' đã tồn tại.")

            member_id = _generate_next_member_id(conn)
            conn.execute(
                "INSERT INTO members (member_id, name, contact, is_deleted) VALUES (?, ?, ?, 0)",
                (member_id, full_name, contact),
            )
            cursor = conn.execute(
                "INSERT INTO accounts (username, password_hash, full_name, role, member_id) "
                "VALUES (?, ?, ?, 'reader', ?)",
                (username, password_hash, full_name, member_id),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            if conn.in_transaction:
                conn.rollback()
            raise ValueError(f"Tên đăng nhập '{username}' đã tồn tại.") from exc
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise

        account_id = cursor.lastrowid
        row = conn.execute(
            "SELECT id, username, full_name, role, member_id, created_at "
            "FROM accounts WHERE id = ?",
            (account_id,),
        ).fetchone()

    assert row is not None
    return _row_to_auth_user(row)


def authenticate_user(
    username: str,
    password: str,
    *,
    db_path: Path | None = None,
) -> AuthUserOut:
    """Authenticate a user by username and password."""
    normalized_username = username.strip()
    if not normalized_username or not password:
        raise PermissionError("Tên đăng nhập hoặc mật khẩu không chính xác.")

    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        row = conn.execute(
            "SELECT id, username, password_hash, full_name, role, member_id, created_at "
            "FROM accounts WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)",
            (normalized_username, normalized_username),
        ).fetchone()
        member_is_deleted = False
        if row is not None and str(row["role"]) == "reader" and row["member_id"]:
            m_row = conn.execute(
                "SELECT is_deleted FROM members WHERE member_id = ?",
                (str(row["member_id"]),),
            ).fetchone()
            member_is_deleted = bool(m_row["is_deleted"]) if m_row is not None else False

    if row is None:
        verify_password(password, _DUMMY_PASSWORD_HASH)
        raise PermissionError("Tên đăng nhập hoặc mật khẩu không chính xác.")

    if not verify_password(password, str(row["password_hash"])):
        raise PermissionError("Tên đăng nhập hoặc mật khẩu không chính xác.")

    if member_is_deleted:
        raise PermissionError("Tài khoản bạn đọc đã bị tạm khóa.")

    return _row_to_auth_user(row)


def get_account_token_version(
    account_id: int,
    *,
    db_path: Path | None = None,
) -> int:
    """Return the current server-side token_version for an account."""
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        row = conn.execute(
            "SELECT token_version FROM accounts WHERE id = ?",
            (account_id,),
        ).fetchone()
    if row is None:
        raise LookupError(f"Không tìm thấy tài khoản với mã '{account_id}'.")
    return int(row["token_version"])


def increment_token_version(
    account_id: int,
    *,
    db_path: Path | None = None,
) -> None:
    """Increment token_version to immediately revoke all active session cookies."""
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        conn.execute(
            "UPDATE accounts SET token_version = token_version + 1 WHERE id = ?",
            (account_id,),
        )
        conn.commit()


def get_account_by_id(
    account_id: int,
    *,
    db_path: Path | None = None,
) -> AuthUserOut:
    """Fetch an account record by primary key."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id, username, full_name, role, member_id, created_at "
            "FROM accounts WHERE id = ?",
            (account_id,),
        ).fetchone()
    if row is None:
        raise LookupError(f"Không tìm thấy tài khoản với mã '{account_id}'.")
    return _row_to_auth_user(row)
