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

from ..config import OTP_SIGNING_SECRET, is_production
from ..db import ensure_auth_schema, get_connection
from ..schemas.auth import AuthUserOut, OtpSentOut, RegisterOtpRequest
from . import auth_service, mail_service

OTP_TTL_SECONDS = 600
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_SECONDS = 60
_EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
_OTP_PATTERN = re.compile(r"^\d{6}$")
_UNIFORM_LOGIN_OTP_ERROR = "Mã OTP không hợp lệ hoặc đã hết hạn."


class OtpRateLimitError(Exception):
    """Raised when a new OTP is requested before the resend cooldown elapsed."""

    def __init__(self, retry_after: int) -> None:
        super().__init__(f"Vui lòng chờ {retry_after} giây trước khi yêu cầu mã mới.")
        self.retry_after = retry_after


def otp_required() -> bool:
    """Direct (OTP-less) registration is disabled in production or unless OTP_REQUIRED=false."""
    if is_production():
        return True
    return os.environ.get("OTP_REQUIRED", "true").strip().lower() not in {"0", "false", "no", "off"}


def normalize_email(email: str) -> str:
    cleaned = email.strip().lower()
    if not _EMAIL_PATTERN.match(cleaned) or len(cleaned) > 254:
        raise ValueError("Địa chỉ email không hợp lệ.")
    return cleaned


def _hash_code(email: str, purpose: str, code: str) -> str:
    message = f"{email}|{purpose}|{code}".encode("utf-8")
    return hmac.new(OTP_SIGNING_SECRET.encode("utf-8"), message, hashlib.sha256).hexdigest()


def _check_and_touch_cooldown(conn, email: str, purpose: str) -> int:
    """Atomically check and update resend cooldown in otp_rate_limits (independent of email_otps)."""
    now = int(time.time())
    conn.execute("BEGIN IMMEDIATE")
    try:
        previous = conn.execute(
            "SELECT last_sent_at FROM otp_rate_limits WHERE email = ? AND purpose = ?",
            (email, purpose),
        ).fetchone()
        if previous is not None:
            elapsed = now - int(previous["last_sent_at"])
            if elapsed < OTP_RESEND_SECONDS:
                conn.rollback()
                raise OtpRateLimitError(OTP_RESEND_SECONDS - elapsed)
        conn.execute(
            "INSERT INTO otp_rate_limits (email, purpose, last_sent_at) VALUES (?, ?, ?) "
            "ON CONFLICT(email, purpose) DO UPDATE SET last_sent_at = excluded.last_sent_at",
            (email, purpose, now),
        )
        conn.commit()
        return now
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise


def _store_code(
    conn,
    email: str,
    purpose: str,
    payload: dict[str, str] | None,
    now: int,
) -> str:
    """Store a fresh OTP row (replacing any previous one) and return the plaintext code."""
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
    return code


def _deliver(conn, email: str, purpose: str, code: str) -> OtpSentOut:
    try:
        channel = mail_service.send_otp_email(email, code, purpose, OTP_TTL_SECONDS // 60)
    except RuntimeError:
        conn.execute("DELETE FROM email_otps WHERE email = ? AND purpose = ?", (email, purpose))
        conn.execute("DELETE FROM otp_rate_limits WHERE email = ? AND purpose = ?", (email, purpose))
        conn.commit()
        raise
    return OtpSentOut(
        message=f"Đã gửi mã OTP gồm 6 chữ số tới {email}.",
        delivery=channel,
        expires_in=OTP_TTL_SECONDS,
        resend_after=OTP_RESEND_SECONDS,
    )


def _consume_code(
    conn,
    email: str,
    purpose: str,
    otp: str,
    *,
    uniform_error: bool = False,
) -> dict[str, str]:
    """Atomically validate and consume an OTP without deleting cooldown state on lockout."""
    cleaned_otp = otp.strip()
    if not _OTP_PATTERN.match(cleaned_otp):
        raise ValueError(_UNIFORM_LOGIN_OTP_ERROR if uniform_error else "Mã OTP phải gồm đúng 6 chữ số.")

    now = int(time.time())
    conn.execute("BEGIN IMMEDIATE")
    try:
        row = conn.execute(
            "SELECT id, code_hash, payload, expires_at, attempts FROM email_otps "
            "WHERE email = ? AND purpose = ? ORDER BY id DESC LIMIT 1",
            (email, purpose),
        ).fetchone()
        if row is None:
            conn.rollback()
            raise ValueError(
                _UNIFORM_LOGIN_OTP_ERROR
                if uniform_error
                else "Chưa có yêu cầu OTP cho email này hoặc mã đã được sử dụng."
            )

        if int(row["expires_at"]) < now:
            conn.execute("DELETE FROM email_otps WHERE id = ?", (row["id"],))
            conn.commit()
            raise ValueError(
                _UNIFORM_LOGIN_OTP_ERROR
                if uniform_error
                else "Mã OTP đã hết hạn. Vui lòng yêu cầu mã mới."
            )

        # Atomically claim one attempt BEFORE verifying hash to prevent WAL/threadpool TOCTOU races.
        cursor = conn.execute(
            "UPDATE email_otps SET attempts = attempts + 1 "
            "WHERE id = ? AND attempts < ? AND expires_at >= ?",
            (row["id"], OTP_MAX_ATTEMPTS, now),
        )
        if cursor.rowcount == 0:
            conn.execute("DELETE FROM email_otps WHERE id = ?", (row["id"],))
            conn.commit()
            raise ValueError(
                _UNIFORM_LOGIN_OTP_ERROR
                if uniform_error
                else "Bạn đã nhập sai quá nhiều lần. Vui lòng yêu cầu mã mới."
            )

        expected = str(row["code_hash"])
        if not hmac.compare_digest(expected, _hash_code(email, purpose, cleaned_otp)):
            new_attempts = int(row["attempts"]) + 1
            remaining = max(OTP_MAX_ATTEMPTS - new_attempts, 0)
            if remaining == 0:
                conn.execute("DELETE FROM email_otps WHERE id = ?", (row["id"],))
            conn.commit()
            raise ValueError(
                _UNIFORM_LOGIN_OTP_ERROR
                if uniform_error
                else f"Mã OTP không chính xác. Bạn còn {remaining} lần thử."
            )

        payload_raw = row["payload"]
        conn.execute("DELETE FROM email_otps WHERE id = ?", (row["id"],))
        conn.commit()
        return json.loads(str(payload_raw)) if payload_raw else {}
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise


def request_register_otp(
    payload: RegisterOtpRequest,
    *,
    db_path: Path | None = None,
) -> OtpSentOut:
    """Validate registration data, enforce cooldown BEFORE PBKDF2, and email an OTP."""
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

        # Check & reserve cooldown BEFORE expensive PBKDF2 hashing (prevents CPU DoS on 429).
        now = _check_and_touch_cooldown(conn, email, "register")
        password_hash = auth_service.hash_password(payload.password)
        code = _store_code(
            conn,
            email,
            "register",
            {
                "username": username,
                "full_name": full_name,
                "password_hash": password_hash,
            },
            now,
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
        pending = _consume_code(conn, normalized, "register", otp, uniform_error=False)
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
    """Email a login OTP if an active account owns the address; reply and cooldown never reveal existence."""
    normalized = normalize_email(email)
    generic = OtpSentOut(
        message=f"Nếu {normalized} đã đăng ký, mã OTP gồm 6 chữ số vừa được gửi tới hộp thư.",
        delivery="smtp" if mail_service.smtp_configured() else "console",
        expires_in=OTP_TTL_SECONDS,
        resend_after=OTP_RESEND_SECONDS,
    )
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        # Always enforce & record cooldown regardless of account existence (prevents 429 enumeration).
        now = _check_and_touch_cooldown(conn, normalized, "login")
        account = conn.execute(
            "SELECT id, role, member_id FROM accounts WHERE LOWER(email) = ?", (normalized,)
        ).fetchone()
        if account is None:
            return generic
        if str(account["role"]) == "reader" and account["member_id"]:
            m_row = conn.execute(
                "SELECT is_deleted FROM members WHERE member_id = ?",
                (str(account["member_id"]),),
            ).fetchone()
            if m_row is not None and bool(m_row["is_deleted"]):
                return generic
        code = _store_code(conn, normalized, "login", None, now)
        _deliver(conn, normalized, "login", code)
    return generic


def verify_login_otp(email: str, otp: str, *, db_path: Path | None = None) -> AuthUserOut:
    """Authenticate with an emailed OTP instead of a password (uniform error prevents enumeration)."""
    normalized = normalize_email(email)
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        _consume_code(conn, normalized, "login", otp, uniform_error=True)
        row = conn.execute(
            "SELECT id, username, full_name, role, member_id, created_at "
            "FROM accounts WHERE LOWER(email) = ?",
            (normalized,),
        ).fetchone()
        if row is None:
            raise ValueError(_UNIFORM_LOGIN_OTP_ERROR)
        if str(row["role"]) == "reader" and row["member_id"]:
            m_row = conn.execute(
                "SELECT is_deleted FROM members WHERE member_id = ?",
                (str(row["member_id"]),),
            ).fetchone()
            if m_row is not None and bool(m_row["is_deleted"]):
                raise ValueError(_UNIFORM_LOGIN_OTP_ERROR)
    return auth_service._row_to_auth_user(row)
