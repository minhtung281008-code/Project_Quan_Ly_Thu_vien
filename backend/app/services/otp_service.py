"""Email OTP business logic for registration and passwordless login. Pure Python."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import time
from pathlib import Path

from ..config import JWT_SECRET
from ..db import ensure_auth_schema, get_connection
from ..schemas.auth import AuthUserOut, OtpSentOut, RegisterOtpRequest
from . import auth_service, mail_service

OTP_TTL_SECONDS = 600
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_SECONDS = 60
_EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
_OTP_PATTERN = re.compile(r"^\d{6}$")


class OtpRateLimitError(Exception):
    """Raised when a new OTP is requested before the resend cooldown elapsed."""

    def __init__(self, retry_after: int) -> None:
        super().__init__(f"Vui lòng chờ {retry_after} giây trước khi yêu cầu mã mới.")
        self.retry_after = retry_after


def otp_required() -> bool:
    """Direct (OTP-less) registration is disabled unless OTP_REQUIRED=false."""
    return os.environ.get("OTP_REQUIRED", "true").strip().lower() not in {"0", "false", "no", "off"}


def normalize_email(email: str) -> str:
    cleaned = email.strip().lower()
    if not _EMAIL_PATTERN.match(cleaned) or len(cleaned) > 254:
        raise ValueError("Địa chỉ email không hợp lệ.")
    return cleaned


def _hash_code(email: str, purpose: str, code: str) -> str:
    message = f"{email}|{purpose}|{code}".encode("utf-8")
    return hmac.new(JWT_SECRET.encode("utf-8"), message, hashlib.sha256).hexdigest()


def _issue_code(
    conn,
    email: str,
    purpose: str,
    payload: dict[str, str] | None,
) -> tuple[str, int]:
    """Store a fresh OTP row (replacing any previous one) and return (code, now)."""
    now = int(time.time())
    previous = conn.execute(
        "SELECT created_at FROM email_otps WHERE email = ? AND purpose = ? ORDER BY id DESC LIMIT 1",
        (email, purpose),
    ).fetchone()
    if previous is not None:
        elapsed = now - int(previous["created_at"])
        if elapsed < OTP_RESEND_SECONDS:
            raise OtpRateLimitError(OTP_RESEND_SECONDS - elapsed)

    code = f"{secrets.randbelow(1_000_000):06d}"
    conn.execute("DELETE FROM email_otps WHERE email = ? AND purpose = ?", (email, purpose))
    conn.execute(
        "INSERT INTO email_otps (email, purpose, code_hash, payload, expires_at, created_at, attempts) "
        "VALUES (?, ?, ?, ?, ?, ?, 0)",
        (
            email,
            purpose,
            _hash_code(email, purpose, code),
            json.dumps(payload) if payload is not None else None,
            now + OTP_TTL_SECONDS,
            now,
        ),
    )
    conn.commit()
    return code, now


def _deliver(conn, email: str, purpose: str, code: str) -> OtpSentOut:
    try:
        channel = mail_service.send_otp_email(email, code, purpose, OTP_TTL_SECONDS // 60)
    except RuntimeError:
        conn.execute("DELETE FROM email_otps WHERE email = ? AND purpose = ?", (email, purpose))
        conn.commit()
        raise
    return OtpSentOut(
        message=f"Đã gửi mã OTP gồm 6 chữ số tới {email}.",
        delivery=channel,
        expires_in=OTP_TTL_SECONDS,
        resend_after=OTP_RESEND_SECONDS,
    )


def _consume_code(conn, email: str, purpose: str, otp: str) -> dict[str, str]:
    """Validate the OTP and return the stored payload; the row is deleted on success."""
    if not _OTP_PATTERN.match(otp.strip()):
        raise ValueError("Mã OTP phải gồm đúng 6 chữ số.")
    row = conn.execute(
        "SELECT id, code_hash, payload, expires_at, attempts FROM email_otps "
        "WHERE email = ? AND purpose = ? ORDER BY id DESC LIMIT 1",
        (email, purpose),
    ).fetchone()
    if row is None:
        raise ValueError("Chưa có yêu cầu OTP cho email này hoặc mã đã được sử dụng.")
    if int(row["expires_at"]) < int(time.time()):
        conn.execute("DELETE FROM email_otps WHERE id = ?", (row["id"],))
        conn.commit()
        raise ValueError("Mã OTP đã hết hạn. Vui lòng yêu cầu mã mới.")
    if int(row["attempts"]) >= OTP_MAX_ATTEMPTS:
        conn.execute("DELETE FROM email_otps WHERE id = ?", (row["id"],))
        conn.commit()
        raise ValueError("Bạn đã nhập sai quá nhiều lần. Vui lòng yêu cầu mã mới.")

    expected = str(row["code_hash"])
    if not hmac.compare_digest(expected, _hash_code(email, purpose, otp.strip())):
        conn.execute("UPDATE email_otps SET attempts = attempts + 1 WHERE id = ?", (row["id"],))
        conn.commit()
        remaining = OTP_MAX_ATTEMPTS - int(row["attempts"]) - 1
        raise ValueError(f"Mã OTP không chính xác. Bạn còn {max(remaining, 0)} lần thử.")

    conn.execute("DELETE FROM email_otps WHERE id = ?", (row["id"],))
    conn.commit()
    return json.loads(str(row["payload"])) if row["payload"] else {}


def request_register_otp(
    payload: RegisterOtpRequest,
    *,
    db_path: Path | None = None,
) -> OtpSentOut:
    """Validate registration data, store it as pending, and email an OTP."""
    username = payload.username.strip()
    full_name = payload.full_name.strip()
    email = normalize_email(payload.email)

    if len(username) < 3:
        raise ValueError("Tên đăng nhập phải có ít nhất 3 ký tự.")
    if any(ch.isspace() for ch in username):
        raise ValueError("Tên đăng nhập không được chứa khoảng trắng.")
    if "@" in username:
        raise ValueError("Tên đăng nhập không được chứa ký tự '@' (hãy dùng email ở ô riêng).")
    if len(payload.password) < 6:
        raise ValueError("Mật khẩu phải có ít nhất 6 ký tự.")
    if not full_name:
        raise ValueError("Họ tên không được để trống.")

    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        if conn.execute(
            "SELECT 1 FROM accounts WHERE LOWER(username) = LOWER(?)", (username,)
        ).fetchone():
            raise ValueError(f"Tên đăng nhập '{username}' đã tồn tại.")
        if conn.execute(
            "SELECT 1 FROM accounts WHERE LOWER(email) = ?", (email,)
        ).fetchone():
            raise ValueError("Email này đã được dùng cho một tài khoản khác.")

        code, _ = _issue_code(
            conn,
            email,
            "register",
            {
                "username": username,
                "full_name": full_name,
                "password_hash": auth_service.hash_password(payload.password),
            },
        )
        return _deliver(conn, email, "register", code)


def verify_register_otp(
    email: str,
    otp: str,
    *,
    db_path: Path | None = None,
) -> AuthUserOut:
    """Confirm the OTP and create the reader account plus its linked member record."""
    normalized = normalize_email(email)
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        pending = _consume_code(conn, normalized, "register", otp)
        if not pending:
            raise ValueError("Dữ liệu đăng ký không còn hợp lệ. Vui lòng đăng ký lại.")

        username = pending["username"]
        if conn.execute(
            "SELECT 1 FROM accounts WHERE LOWER(username) = LOWER(?) OR LOWER(email) = ?",
            (username, normalized),
        ).fetchone():
            raise ValueError("Tên đăng nhập hoặc email đã được đăng ký trước đó.")

        member_id = auth_service._generate_next_member_id(conn)
        conn.execute(
            "INSERT INTO members (member_id, name, contact, is_deleted) VALUES (?, ?, ?, 0)",
            (member_id, pending["full_name"], normalized),
        )
        cursor = conn.execute(
            "INSERT INTO accounts (username, password_hash, full_name, role, member_id, email) "
            "VALUES (?, ?, ?, 'reader', ?, ?)",
            (username, pending["password_hash"], pending["full_name"], member_id, normalized),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, username, full_name, role, member_id, created_at FROM accounts WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    assert row is not None
    return auth_service._row_to_auth_user(row)


def request_login_otp(email: str, *, db_path: Path | None = None) -> OtpSentOut:
    """Email a login OTP if an account owns the address; the reply never reveals existence."""
    normalized = normalize_email(email)
    generic = OtpSentOut(
        message=f"Nếu {normalized} đã đăng ký, mã OTP gồm 6 chữ số vừa được gửi tới hộp thư.",
        delivery="smtp" if mail_service.smtp_configured() else "console",
        expires_in=OTP_TTL_SECONDS,
        resend_after=OTP_RESEND_SECONDS,
    )
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        account = conn.execute(
            "SELECT id FROM accounts WHERE LOWER(email) = ?", (normalized,)
        ).fetchone()
        if account is None:
            return generic
        code, _ = _issue_code(conn, normalized, "login", None)
        _deliver(conn, normalized, "login", code)
    return generic


def verify_login_otp(email: str, otp: str, *, db_path: Path | None = None) -> AuthUserOut:
    """Authenticate with an emailed OTP instead of a password."""
    normalized = normalize_email(email)
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        _consume_code(conn, normalized, "login", otp)
        row = conn.execute(
            "SELECT id, username, full_name, role, member_id, created_at "
            "FROM accounts WHERE LOWER(email) = ?",
            (normalized,),
        ).fetchone()
    if row is None:
        raise ValueError("Không tìm thấy tài khoản gắn với email này.")
    return auth_service._row_to_auth_user(row)
