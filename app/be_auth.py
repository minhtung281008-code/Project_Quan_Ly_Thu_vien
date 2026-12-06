"""[BE - Tùng] Xác thực đăng nhập và quản lý phiên cookie ký HMAC."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from pathlib import Path
from typing import Optional

from app import config
from app.be_book_storage import load_accounts, verify_password
from app.models import AccountInfo


def authenticate_user(
    username: str, password: str, accounts_path: Optional[Path] = None
) -> Optional[AccountInfo]:
    """Xác thực tài khoản; trả về AccountInfo nếu hợp lệ, ngược lại None."""
    accounts = load_accounts(accounts_path or config.ACCOUNTS_PATH)
    record = accounts.get(username)
    if not record:
        return None
    pw_hash, full_name = record
    if not verify_password(password, pw_hash):
        return None
    return AccountInfo(username=username, full_name=full_name)


def create_session_token(
    account: AccountInfo,
    secret: Optional[str] = None,
    ttl_seconds: Optional[int] = None,
) -> str:
    """Tạo token phiên đăng nhập được ký HMAC-SHA256."""
    sec = secret or config.SESSION_SECRET
    ttl = ttl_seconds or config.SESSION_TTL_SECONDS
    payload = {
        "u": account.username,
        "n": account.full_name,
        "exp": int(time.time()) + ttl,
    }
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii")
    sig = hmac.new(sec.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def verify_session_token(
    token: Optional[str], secret: Optional[str] = None
) -> Optional[AccountInfo]:
    """Giải mã và kiểm tra chữ ký + hạn của token phiên."""
    if not token or "." not in token:
        return None
    sec = secret or config.SESSION_SECRET
    b64, sig = token.rsplit(".", 1)
    expected = hmac.new(
        sec.encode("utf-8"), b64.encode("ascii"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        data = json.loads(base64.urlsafe_b64decode(b64.encode("ascii")).decode("utf-8"))
        if int(data.get("exp", 0)) < int(time.time()):
            return None
        return AccountInfo(username=str(data["u"]), full_name=str(data["n"]))
    except Exception:
        return None
