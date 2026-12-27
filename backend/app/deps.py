"""Authentication session helpers (HMAC-SHA256 cookie) and RBAC dependencies."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Any, Literal

from fastapi import Depends, HTTPException, Request, status

from .config import JWT_EXPIRE_MINUTES, SESSION_COOKIE_NAME, SESSION_SIGNING_SECRET
from .db import ensure_auth_schema, get_connection

UserRole = Literal["librarian", "reader"]


@dataclass(frozen=True)
class SessionUser:
    """Authenticated user extracted from the signed session cookie."""

    id: int
    username: str
    full_name: str
    role: UserRole
    member_id: str | None = None
    token_version: int = 0


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def _sign(payload_b64: str, secret: str) -> str:
    return hmac.new(
        secret.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()


def create_session_token(
    user_data: dict[str, Any],
    *,
    secret: str | None = None,
    expire_minutes: int | None = None,
) -> str:
    """Create a signed HMAC-SHA256 session token with expiration timestamp."""
    signing_secret = secret if secret is not None else SESSION_SIGNING_SECRET
    if not signing_secret or not signing_secret.strip():
        raise ValueError("Khóa ký phiên đăng nhập không được để trống.")
    ttl_minutes = expire_minutes if expire_minutes is not None else JWT_EXPIRE_MINUTES
    now = int(time.time())
    payload = {
        "id": int(user_data["id"]),
        "username": str(user_data["username"]),
        "full_name": str(user_data.get("full_name", "")),
        "role": str(user_data["role"]),
        "member_id": user_data.get("member_id"),
        "tv": int(user_data.get("token_version", 0)),
        "iat": now,
        "exp": now + max(1, ttl_minutes) * 60,
    }
    encoded = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    )
    signature = _sign(encoded, signing_secret)
    return f"{encoded}.{signature}"


def verify_session_token(
    token: str,
    *,
    secret: str | None = None,
) -> SessionUser | None:
    """Validate token signature and expiry; return SessionUser or None if invalid."""
    if not token or "." not in token:
        return None
    parts = token.split(".", 1)
    if len(parts) != 2:
        return None
    encoded, provided_sig = parts
    signing_secret = secret if secret is not None else SESSION_SIGNING_SECRET
    if not signing_secret or not signing_secret.strip():
        return None
    expected_sig = _sign(encoded, signing_secret)
    if not hmac.compare_digest(provided_sig, expected_sig):
        return None

    try:
        raw_payload = json.loads(_b64url_decode(encoded).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None

    if not isinstance(raw_payload, dict):
        return None

    exp = raw_payload.get("exp")
    if not isinstance(exp, (int, float)) or exp <= time.time():
        return None

    role = raw_payload.get("role")
    if role not in ("librarian", "reader"):
        return None

    try:
        user_id = int(raw_payload["id"])
        username = str(raw_payload["username"])
        full_name = str(raw_payload.get("full_name", ""))
        token_version = int(raw_payload.get("tv", 0))
    except (KeyError, TypeError, ValueError):
        return None

    member_id_raw = raw_payload.get("member_id")
    member_id = str(member_id_raw) if member_id_raw is not None else None

    return SessionUser(
        id=user_id,
        username=username,
        full_name=full_name,
        role=role,
        member_id=member_id,
        token_version=token_version,
    )


def _validate_session_against_db(session_user: SessionUser) -> SessionUser | None:
    """Verify the account still exists, matches role/token_version, and is not soft-deleted."""
    with get_connection() as conn:
        ensure_auth_schema(conn)
        row = conn.execute(
            "SELECT id, username, full_name, role, member_id, token_version "
            "FROM accounts WHERE id = ?",
            (session_user.id,),
        ).fetchone()
        if row is None:
            return None
        db_role = str(row["role"])
        if db_role not in ("librarian", "reader") or db_role != session_user.role:
            return None
        if int(row["token_version"]) != session_user.token_version:
            return None

        member_id_raw = row["member_id"]
        member_id = str(member_id_raw) if member_id_raw is not None else None
        if db_role == "reader" and member_id:
            member_row = conn.execute(
                "SELECT is_deleted FROM members WHERE member_id = ?",
                (member_id,),
            ).fetchone()
            if member_row is not None and bool(member_row["is_deleted"]):
                return None

        return SessionUser(
            id=int(row["id"]),
            username=str(row["username"]),
            full_name=str(row["full_name"]),
            role=db_role,
            member_id=member_id,
            token_version=int(row["token_version"]),
        )


def get_current_user_optional(request: Request) -> SessionUser | None:
    """Return authenticated SessionUser from cookie if present, valid, and active in DB."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None
    session_user = verify_session_token(token)
    if session_user is None:
        return None
    return _validate_session_against_db(session_user)


def require_user(request: Request) -> SessionUser:
    """FastAPI dependency requiring any authenticated user."""
    user = get_current_user_optional(request)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Vui lòng đăng nhập để tiếp tục.",
        )
    return user


def require_librarian(user: SessionUser = Depends(require_user)) -> SessionUser:
    """FastAPI dependency requiring librarian role."""
    if user.role != "librarian":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ thủ thư mới có quyền thực hiện thao tác này.",
        )
    return user
