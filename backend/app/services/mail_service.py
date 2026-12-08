"""SMTP (Gmail) delivery of one-time passcodes. Pure Python, no FastAPI imports."""

from __future__ import annotations

import os
import smtplib
import ssl
import sys
from email.message import EmailMessage
from typing import Literal

DeliveryChannel = Literal["smtp", "console"]

_PURPOSE_TEXT = {
    "register": "xác thực đăng ký tài khoản",
    "login": "đăng nhập",
}


def smtp_configured() -> bool:
    """True when SMTP_USER and SMTP_PASSWORD are present in the environment."""
    return bool(os.environ.get("SMTP_USER", "").strip() and os.environ.get("SMTP_PASSWORD", "").strip())


def _is_production() -> bool:
    return os.environ.get("APP_ENV", "development").strip().lower() == "production"


def send_otp_email(to_email: str, code: str, purpose: str, ttl_minutes: int) -> DeliveryChannel:
    """Send the OTP by email. Without SMTP it prints to the server console (non-production only)."""
    if not smtp_configured():
        if _is_production():
            raise RuntimeError("Máy chủ chưa cấu hình gửi email (SMTP_USER / SMTP_PASSWORD).")
        print(f"[DEV OTP] {purpose} -> {to_email}: {code}", file=sys.stderr, flush=True)
        return "console"

    host = os.environ.get("SMTP_HOST", "smtp.gmail.com").strip() or "smtp.gmail.com"
    try:
        port = int(os.environ.get("SMTP_PORT", "587").strip() or "587")
    except ValueError:
        port = 587
    user = os.environ["SMTP_USER"].strip()
    password = os.environ["SMTP_PASSWORD"].strip().replace(" ", "")
    sender = os.environ.get("SMTP_FROM", "").strip() or user

    message = EmailMessage()
    message["Subject"] = f"[Thư Viện Số] Mã OTP {_PURPOSE_TEXT.get(purpose, 'xác thực')}: {code}"
    message["From"] = f"Thư Viện Số <{sender}>"
    message["To"] = to_email
    message.set_content(
        f"Mã OTP {_PURPOSE_TEXT.get(purpose, 'xác thực')} của bạn là: {code}\n\n"
        f"Mã có hiệu lực trong {ttl_minutes} phút. Tuyệt đối không chia sẻ mã này cho bất kỳ ai.\n"
        "Nếu bạn không thực hiện yêu cầu này, hãy bỏ qua email.\n\n"
        "— Thư Viện Số · Trung tâm Học liệu"
    )

    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port, context=ssl.create_default_context(), timeout=15) as server:
                server.login(user, password)
                server.send_message(message)
        else:
            with smtplib.SMTP(host, port, timeout=15) as server:
                server.starttls(context=ssl.create_default_context())
                server.login(user, password)
                server.send_message(message)
    except (smtplib.SMTPException, OSError) as exc:
        raise RuntimeError("Không thể gửi email OTP. Vui lòng kiểm tra cấu hình SMTP.") from exc
    return "smtp"
