"""SMTP (Gmail) delivery for OTP passcodes and overdue reminders. Pure Python, no FastAPI imports."""

from __future__ import annotations

import html
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage
from typing import Literal

from ..config import is_production

DeliveryChannel = Literal["smtp", "console"]

_PURPOSE_TEXT = {
    "register": "xác thực đăng ký tài khoản",
    "login": "đăng nhập",
}


def smtp_configured() -> bool:
    """True when SMTP_USER and SMTP_PASSWORD are present in the environment."""
    return bool(os.environ.get("SMTP_USER", "").strip() and os.environ.get("SMTP_PASSWORD", "").strip())


def _is_production() -> bool:
    return is_production()


def _send_email(
    *,
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
    require_smtp_in_prod: bool = True,
    dev_log_line: str = "",
    error_message: str = "Không thể gửi email. Vui lòng kiểm tra cấu hình SMTP.",
) -> DeliveryChannel:
    """Send an email via Gmail SMTP, or fall back to stderr console logging when SMTP is unset."""
    if not smtp_configured():
        if require_smtp_in_prod and _is_production():
            raise RuntimeError("Máy chủ chưa cấu hình gửi email (SMTP_USER / SMTP_PASSWORD).")
        log_msg = dev_log_line or f"[DEV MAIL] -> {to_email}: {subject}"
        print(log_msg, file=sys.stderr, flush=True)
        return "console"

    host = os.environ.get("SMTP_HOST", "smtp.gmail.com").strip() or "smtp.gmail.com"
    try:
        port = int(os.environ.get("SMTP_PORT", "587").strip() or "587")
    except ValueError:
        port = 587
    user = os.environ["SMTP_USER"].strip()
    password = os.environ["SMTP_PASSWORD"].strip().replace(" ", "")
    sender = os.environ.get("SMTP_FROM", "").strip() or user

    clean_subject = " ".join(subject.replace("\r", " ").replace("\n", " ").split())
    if "\r" in to_email or "\n" in to_email:
        raise ValueError("Địa chỉ email người nhận không hợp lệ.")

    message = EmailMessage()
    message["Subject"] = clean_subject
    message["From"] = f"Thư Viện Số <{sender}>"
    message["To"] = to_email.strip()
    message.set_content(text_body)
    if html_body:
        message.add_alternative(html_body, subtype="html")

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
        raise RuntimeError(error_message) from exc
    return "smtp"


def send_otp_email(to_email: str, code: str, purpose: str, ttl_minutes: int) -> DeliveryChannel:
    """Send the OTP by email. Without SMTP it prints to the server console (non-production only)."""
    action_text = _PURPOSE_TEXT.get(purpose, "xác thực")
    return _send_email(
        to_email=to_email,
        subject=f"[Thư Viện Số] Mã OTP {action_text}: {code}",
        text_body=(
            f"Mã OTP {action_text} của bạn là: {code}\n\n"
            f"Mã có hiệu lực trong {ttl_minutes} phút. Tuyệt đối không chia sẻ mã này cho bất kỳ ai.\n"
            "Nếu bạn không thực hiện yêu cầu này, hãy bỏ qua email.\n\n"
            "— Thư Viện Số · Trung tâm Học liệu"
        ),
        require_smtp_in_prod=True,
        dev_log_line=f"[DEV OTP] {purpose} -> {to_email}: {code}",
        error_message="Không thể gửi email OTP. Vui lòng kiểm tra cấu hình SMTP.",
    )


def _format_vnd(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + " đ"


def _format_iso_to_vn(iso_date: str) -> str:
    parts = iso_date[:10].split("-")
    if len(parts) == 3:
        return f"{parts[2]}/{parts[1]}/{parts[0]}"
    return iso_date


def send_overdue_reminder_email(
    *,
    to_email: str,
    member_name: str,
    loan_id: str,
    book_title: str,
    due_date: str,
    overdue_days: int,
    estimated_fine: int,
    custom_note: str | None = None,
) -> DeliveryChannel:
    """Send an overdue book return reminder email (falls back to console log if SMTP is unset)."""
    due_vn = _format_iso_to_vn(due_date)
    fine_str = _format_vnd(estimated_fine)
    clean_note = (custom_note or "").strip()

    esc_member = html.escape(member_name)
    esc_book = html.escape(book_title)
    esc_loan = html.escape(loan_id)
    esc_note = html.escape(clean_note)

    note_plain = f"\nLời nhắn từ thủ thư: {clean_note}\n" if clean_note else ""
    note_html = (
        f'<p style="margin:12px 0;padding:10px 14px;background:#FFF0F0;border-left:3px solid #5C1D13;color:#2E1417;">'
        f"<strong>Lời nhắn từ thủ thư:</strong> {esc_note}</p>"
        if clean_note
        else ""
    )

    subject = f"[Thư Viện Số] Nhắc trả sách quá hạn {overdue_days} ngày — {book_title} ({loan_id})"
    text_body = (
        f"Chào {member_name},\n\n"
        f"Phiếu mượn {loan_id} của bạn tại Thư Viện Số hiện đã quá hạn trả:\n"
        f"- Đầu sách: {book_title}\n"
        f"- Hạn trả: {due_vn}\n"
        f"- Số ngày quá hạn: {overdue_days} ngày\n"
        f"- Phí phạt tạm tính: {fine_str} (5.000 đ / ngày trễ)\n"
        f"{note_plain}\n"
        "Vui lòng mang sách đến Quầy Thủ thư để hoàn tất thủ tục trả sách sớm nhất nhằm tránh phát sinh thêm phí phạt.\n\n"
        "— Thư Viện Số · Trung tâm Học liệu"
    )
    html_body = (
        '<div style="font-family:Ubuntu,Arial,sans-serif;max-width:560px;margin:0 auto;color:#2E1417;'
        'background:#FFF8F7;border:1px solid #DAC1BD;border-radius:8px;overflow:hidden;">'
        '<div style="background:#5C1D13;color:#FFFFFF;padding:18px 24px;">'
        '<h2 style="margin:0;font-size:18px;">Thư Viện Số · Thông báo nhắc trả sách quá hạn</h2>'
        "</div>"
        '<div style="padding:20px 24px;font-size:14px;line-height:1.6;">'
        f"<p style=\"margin-top:0;\">Chào <strong>{esc_member}</strong>,</p>"
        f"<p>Phiếu mượn <code>{esc_loan}</code> của bạn hiện đã quá hạn <strong>{overdue_days} ngày</strong>:</p>"
        '<table style="width:100%;border-collapse:collapse;margin:14px 0;background:#FFFFFF;border:1px solid #DAC1BD;">'
        f'<tr><td style="padding:8px 12px;color:#544340;border-bottom:1px solid #DAC1BD;">Đầu sách</td>'
        f'<td style="padding:8px 12px;font-weight:700;border-bottom:1px solid #DAC1BD;">{esc_book}</td></tr>'
        f'<tr><td style="padding:8px 12px;color:#544340;border-bottom:1px solid #DAC1BD;">Hạn trả gốc</td>'
        f'<td style="padding:8px 12px;font-family:monospace;border-bottom:1px solid #DAC1BD;">{due_vn}</td></tr>'
        f'<tr><td style="padding:8px 12px;color:#544340;border-bottom:1px solid #DAC1BD;">Quá hạn</td>'
        f'<td style="padding:8px 12px;color:#BA1A1A;font-weight:700;border-bottom:1px solid #DAC1BD;">{overdue_days} ngày</td></tr>'
        f'<tr><td style="padding:8px 12px;color:#544340;">Phí phạt tạm tính</td>'
        f'<td style="padding:8px 12px;color:#BA1A1A;font-weight:700;">{fine_str}</td></tr>'
        "</table>"
        f"{note_html}"
        "<p>Vui lòng mang sách đến <strong>Quầy Thủ thư</strong> để trả sách sớm nhất nhằm tránh phát sinh thêm phí phạt.</p>"
        '<p style="margin-bottom:0;color:#544340;font-size:12px;">— Thư Viện Số · Trung tâm Học liệu</p>'
        "</div></div>"
    )

    return _send_email(
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
        require_smtp_in_prod=True,
        dev_log_line=(
            f"[REMINDER] loan={loan_id} -> {to_email} "
            f"(book={book_title}, overdue={overdue_days}d, fine={fine_str})"
        ),
        error_message="Không thể gửi email nhắc quá hạn. Vui lòng kiểm tra cấu hình SMTP.",
    )
