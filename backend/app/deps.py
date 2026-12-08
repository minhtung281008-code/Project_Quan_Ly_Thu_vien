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

from .config import JWT_EXPIRE_MINUTES, JWT_SECRET, SESSION_COOKIE_NAME

UserRole = Literal["librarian", "reader"]


@dataclass(frozen=True)
class SessionUser:
    """Authenticated user extracted from the signed session cookie."""

    id: int
    username: str
    full_name: str
    role: UserRole
    member_id: str | None = None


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
    signing_secret = secret if secret is not None else JWT_SECRET
    ttl_minutes = expire_minutes if expire_minutes is not None else JWT_EXPIRE_MINUTES
    now = int(time.time())
    payload = {
        "id": int(user_data["id"]),
        "username": str(user_data["username"]),
        "full_name": str(user_data.get("full_name", "")),
        "role": str(user_data["role"]),
        "member_id": user_data.get("member_id"),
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
    signing_secret = secret if secret is not None else JWT_SECRET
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
    )


def get_current_user_optional(request: Request) -> SessionUser | None:
    """Return authenticated SessionUser from cookie if present and valid."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None
    return verify_session_token(token)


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
