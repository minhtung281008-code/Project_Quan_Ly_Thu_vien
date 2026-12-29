"""Pure-Python business logic for loan workflow (borrow, approve/reject, renew, return)."""

from __future__ import annotations

import re
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from ..config import FINE_PER_DAY, LOAN_DAYS, MAX_ACTIVE_LOANS, RENEW_DAYS
from ..db import ensure_auth_schema, ensure_loan_reminder_schema, get_connection
from ..schemas.loan import (
    BulkReminderFailure,
    BulkReminderResponse,
    LoanDisplayStatus,
    LoanOut,
    LoanReminderResult,
    LoanStatus,
)
from . import mail_service

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

VALID_FILTER_STATUSES: frozenset[str] = frozenset(
    {"all", "pending", "active", "overdue", "returned", "rejected"}
)

_ENRICHED_LOAN_SELECT = """
SELECT
    l.loan_id,
    l.book_id,
    l.member_id,
    l.borrow_date,
    l.due_date,
    l.return_date,
    l.renew_count,
    l.fine,
    l.status,
    l.last_reminded_at,
    b.title AS book_title,
    m.name AS member_name,
    m.contact AS member_contact,
    (
        SELECT a.email
        FROM accounts a
        WHERE a.member_id = l.member_id
          AND a.email IS NOT NULL
          AND TRIM(a.email) != ''
        LIMIT 1
    ) AS account_email
FROM loans l
LEFT JOIN books b ON l.book_id = b.book_id
LEFT JOIN members m ON l.member_id = m.member_id
"""


def _resolve_email(account_email: object, member_contact: object) -> str | None:
    for raw in (account_email, member_contact):
        if raw is None:
            continue
        candidate = str(raw).strip()
        if _EMAIL_RE.match(candidate):
            return candidate
    return None


def _parse_iso_date(raw: date | str) -> date:
    if isinstance(raw, date):
        return raw
    try:
        return date.fromisoformat(raw.strip()[:10])
    except ValueError as exc:
        raise ValueError(f"Định dạng ngày không hợp lệ (cần YYYY-MM-DD): '{raw}'.") from exc


def _row_to_loan_out(row: sqlite3.Row, ref_date: date | None = None) -> LoanOut:
    today = ref_date if ref_date is not None else date.today()
    raw_status = str(row["status"])
    status_val: LoanStatus = raw_status  # type: ignore[assignment]

    overdue_days = 0
    is_overdue = False
    estimated_fine = 0
    display_status: LoanDisplayStatus = raw_status  # type: ignore[assignment]

    if status_val == "active":
        due = _parse_iso_date(str(row["due_date"]))
        overdue_days = max(0, (today - due).days)
        is_overdue = overdue_days > 0
        estimated_fine = overdue_days * FINE_PER_DAY
        if is_overdue:
            display_status = "overdue"

    return LoanOut(
        loan_id=str(row["loan_id"]),
        book_id=str(row["book_id"]),
        member_id=str(row["member_id"]),
        borrow_date=str(row["borrow_date"]),
        due_date=str(row["due_date"]),
        return_date=str(row["return_date"]) if row["return_date"] is not None else None,
        renew_count=int(row["renew_count"]),
        fine=int(row["fine"]),
        status=status_val,
        display_status=display_status,
        book_title=str(row["book_title"]) if row["book_title"] is not None else None,
        member_name=str(row["member_name"]) if row["member_name"] is not None else None,
        member_email=_resolve_email(row["account_email"], row["member_contact"]),
        last_reminded_at=(
            str(row["last_reminded_at"]) if row["last_reminded_at"] is not None else None
        ),
        is_overdue=is_overdue,
        overdue_days=overdue_days,
        estimated_fine=estimated_fine,
    )


def _fetch_enriched_loan(
    conn: sqlite3.Connection,
    loan_id: str,
    ref_date: date | None = None,
) -> LoanOut:
    ensure_auth_schema(conn)
    ensure_loan_reminder_schema(conn)
    row = conn.execute(
        f"{_ENRICHED_LOAN_SELECT} WHERE l.loan_id = ?",
        (loan_id,),
    ).fetchone()
    if row is None:
        raise LookupError(f"Không tìm thấy phiếu mượn '{loan_id}'.")
    return _row_to_loan_out(row, ref_date=ref_date)


def _generate_loan_id(conn: sqlite3.Connection) -> str:
    rows = conn.execute("SELECT loan_id FROM loans").fetchall()
    max_num = 0
    for row in rows:
        lid = str(row["loan_id"]).strip().upper()
        if lid.startswith("L") and lid[1:].isdigit():
            max_num = max(max_num, int(lid[1:]))
    next_num = max_num + 1
    candidate = f"L{next_num:03d}"
    while conn.execute(
        "SELECT 1 FROM loans WHERE loan_id = ?", (candidate,)
    ).fetchone():
        next_num += 1
        candidate = f"L{next_num:03d}"
    return candidate


def list_loans(
    status: str = "all",
    *,
    today: date | None = None,
    db_path: Path | None = None,
) -> list[LoanOut]:
    """List loans filtered by status, enriched with book title, member name, and overdue info."""
    normalized = (status or "all").strip().lower()
    if normalized not in VALID_FILTER_STATUSES:
        raise ValueError(
            f"Trạng thái lọc không hợp lệ: '{status}'. "
            f"Hỗ trợ: {', '.join(sorted(VALID_FILTER_STATUSES))}."
        )

    ref_date = today if today is not None else date.today()
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        ensure_loan_reminder_schema(conn)
        rows = conn.execute(
            f"{_ENRICHED_LOAN_SELECT} ORDER BY l.borrow_date DESC, l.loan_id DESC"
        ).fetchall()

    loans = [_row_to_loan_out(row, ref_date=ref_date) for row in rows]
    if normalized == "all":
        return loans
    if normalized == "overdue":
        return [loan for loan in loans if loan.status == "active" and loan.is_overdue]
    return [loan for loan in loans if loan.status == normalized]


def create_direct_loan(
    book_id: str,
    member_id: str,
    borrow_date: date | str | None = None,
    *,
    db_path: Path | None = None,
) -> LoanOut:
    """Create an active loan directly (librarian action), decrementing book availability."""
    clean_book_id = book_id.strip()
    clean_member_id = member_id.strip()
    if not clean_book_id or not clean_member_id:
        raise ValueError("Mã sách và mã bạn đọc không được để trống.")

    b_date = _parse_iso_date(borrow_date) if borrow_date is not None else date.today()
    d_date = b_date + timedelta(days=LOAN_DAYS)

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            book = conn.execute(
                "SELECT book_id, available, is_deleted FROM books WHERE vn_lower(book_id) = vn_lower(?)",
                (clean_book_id,),
            ).fetchone()
            if book is None:
                raise LookupError(f"Không tìm thấy sách '{clean_book_id}'.")
            canonical_book_id = str(book["book_id"])
            if int(book["is_deleted"]) != 0:
                raise ValueError(f"Sách '{canonical_book_id}' đã bị xóa, không thể cho mượn.")
            if int(book["available"]) <= 0:
                raise ValueError(f"Sách '{canonical_book_id}' hiện đã hết bản khả dụng.")

            member = conn.execute(
                "SELECT member_id, is_deleted FROM members WHERE vn_lower(member_id) = vn_lower(?)",
                (clean_member_id,),
            ).fetchone()
            if member is None:
                raise LookupError(f"Không tìm thấy bạn đọc '{clean_member_id}'.")
            canonical_member_id = str(member["member_id"])
            if int(member["is_deleted"]) != 0:
                raise ValueError(f"Bạn đọc '{canonical_member_id}' đã bị xóa, không thể mượn sách.")

            active_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM loans WHERE member_id = ? AND status = 'active'",
                (canonical_member_id,),
            ).fetchone()
            active_count = int(active_row["cnt"]) if active_row is not None else 0
            if active_count >= MAX_ACTIVE_LOANS:
                raise ValueError(
                    f"Bạn đọc '{canonical_member_id}' đã đạt giới hạn tối đa "
                    f"{MAX_ACTIVE_LOANS} phiếu đang mượn."
                )

            cursor = conn.execute(
                "UPDATE books SET available = available - 1 "
                "WHERE book_id = ? AND is_deleted = 0 AND available > 0",
                (canonical_book_id,),
            )
            if cursor.rowcount != 1:
                raise ValueError(f"Sách '{canonical_book_id}' hiện đã hết bản khả dụng.")

            loan_id = _generate_loan_id(conn)
            conn.execute(
                "INSERT INTO loans "
                "(loan_id, book_id, member_id, borrow_date, due_date, return_date, renew_count, fine, status) "
                "VALUES (?, ?, ?, ?, ?, NULL, 0, 0, 'active')",
                (loan_id, canonical_book_id, canonical_member_id, b_date.isoformat(), d_date.isoformat()),
            )
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        return _fetch_enriched_loan(conn, loan_id, ref_date=b_date)


def approve_loan(
    loan_id: str,
    *,
    today: date | None = None,
    db_path: Path | None = None,
) -> LoanOut:
    """Approve a pending loan request, activating it and decrementing book availability."""
    clean_loan_id = loan_id.strip()
    ref_date = today if today is not None else date.today()
    due_date = ref_date + timedelta(days=LOAN_DAYS)

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            loan = conn.execute(
                "SELECT loan_id, book_id, member_id, status FROM loans WHERE vn_lower(loan_id) = vn_lower(?)",
                (clean_loan_id,),
            ).fetchone()
            if loan is None:
                raise LookupError(f"Không tìm thấy phiếu mượn '{clean_loan_id}'.")
            canonical_loan_id = str(loan["loan_id"])
            if str(loan["status"]) != "pending":
                raise ValueError(
                    f"Chỉ có thể duyệt phiếu đang chờ duyệt (trạng thái hiện tại: '{loan['status']}')."
                )

            book_id = str(loan["book_id"])
            member_id = str(loan["member_id"])

            book = conn.execute(
                "SELECT available, is_deleted FROM books WHERE book_id = ?",
                (book_id,),
            ).fetchone()
            if book is None or int(book["is_deleted"]) != 0:
                raise ValueError(f"Sách '{book_id}' không còn tồn tại hoặc đã bị xóa.")
            if int(book["available"]) <= 0:
                raise ValueError(f"Sách '{book_id}' đã hết bản khả dụng, không thể duyệt.")

            member = conn.execute(
                "SELECT is_deleted FROM members WHERE member_id = ?",
                (member_id,),
            ).fetchone()
            if member is None or int(member["is_deleted"]) != 0:
                raise ValueError(f"Bạn đọc '{member_id}' không còn hoạt động.")

            active_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM loans WHERE member_id = ? AND status = 'active'",
                (member_id,),
            ).fetchone()
            active_count = int(active_row["cnt"]) if active_row is not None else 0
            if active_count >= MAX_ACTIVE_LOANS:
                raise ValueError(
                    f"Bạn đọc '{member_id}' đã đạt giới hạn tối đa "
                    f"{MAX_ACTIVE_LOANS} phiếu đang mượn."
                )

            loan_cursor = conn.execute(
                "UPDATE loans SET status = 'active', borrow_date = ?, due_date = ? "
                "WHERE loan_id = ? AND status = 'pending'",
                (ref_date.isoformat(), due_date.isoformat(), canonical_loan_id),
            )
            if loan_cursor.rowcount != 1:
                raise ValueError("Phiếu mượn không còn ở trạng thái chờ duyệt.")

            book_cursor = conn.execute(
                "UPDATE books SET available = available - 1 "
                "WHERE book_id = ? AND is_deleted = 0 AND available > 0",
                (book_id,),
            )
            if book_cursor.rowcount != 1:
                raise ValueError(f"Sách '{book_id}' đã hết bản khả dụng, không thể duyệt.")

            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        return _fetch_enriched_loan(conn, canonical_loan_id, ref_date=ref_date)


def reject_loan(
    loan_id: str,
    *,
    db_path: Path | None = None,
) -> LoanOut:
    """Reject a pending loan request without modifying book inventory."""
    clean_loan_id = loan_id.strip()

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            loan = conn.execute(
                "SELECT loan_id, status FROM loans WHERE vn_lower(loan_id) = vn_lower(?)",
                (clean_loan_id,),
            ).fetchone()
            if loan is None:
                raise LookupError(f"Không tìm thấy phiếu mượn '{clean_loan_id}'.")
            canonical_loan_id = str(loan["loan_id"])
            if str(loan["status"]) != "pending":
                raise ValueError(
                    f"Chỉ có thể từ chối phiếu đang chờ duyệt (trạng thái hiện tại: '{loan['status']}')."
                )

            cursor = conn.execute(
                "UPDATE loans SET status = 'rejected' WHERE loan_id = ? AND status = 'pending'",
                (canonical_loan_id,),
            )
            if cursor.rowcount != 1:
                raise ValueError("Phiếu mượn không còn ở trạng thái chờ duyệt.")
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        return _fetch_enriched_loan(conn, canonical_loan_id)


def renew_loan(
    loan_id: str,
    requester_role: str,
    requester_member_id: str | None = None,
    *,
    today: date | None = None,
    db_path: Path | None = None,
) -> LoanOut:
    """Renew an active, non-overdue loan by RENEW_DAYS (max 1 renewal)."""
    clean_loan_id = loan_id.strip()
    ref_date = today if today is not None else date.today()

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            loan = conn.execute(
                "SELECT loan_id, member_id, due_date, renew_count, status FROM loans WHERE loan_id = ?",
                (clean_loan_id,),
            ).fetchone()
            if loan is None:
                raise LookupError(f"Không tìm thấy phiếu mượn '{clean_loan_id}'.")

            if requester_role == "reader":
                if str(loan["member_id"]) != (requester_member_id or ""):
                    raise PermissionError("Bạn đọc chỉ được phép gia hạn phiếu mượn của chính mình.")
                m_row = conn.execute(
                    "SELECT is_deleted FROM members WHERE member_id = ?",
                    (str(loan["member_id"]),),
                ).fetchone()
                if m_row is not None and bool(m_row["is_deleted"]):
                    raise PermissionError("Tài khoản bạn đọc đã bị tạm khóa, không thể gia hạn.")

            if str(loan["status"]) != "active":
                raise ValueError("Chỉ có thể gia hạn phiếu đang ở trạng thái đang mượn.")

            if int(loan["renew_count"]) >= 1:
                raise ValueError("Phiếu mượn đã đạt số lần gia hạn tối đa (1 lần).")

            current_due = _parse_iso_date(str(loan["due_date"]))
            if ref_date > current_due:
                raise ValueError("Không thể gia hạn phiếu mượn đã quá hạn trả.")

            new_due = current_due + timedelta(days=RENEW_DAYS)
            cursor = conn.execute(
                "UPDATE loans SET due_date = ?, renew_count = renew_count + 1 "
                "WHERE loan_id = ? AND status = 'active' AND renew_count = 0",
                (new_due.isoformat(), clean_loan_id),
            )
            if cursor.rowcount != 1:
                raise ValueError("Phiếu mượn đã đạt số lần gia hạn tối đa hoặc không còn hợp lệ.")
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        return _fetch_enriched_loan(conn, clean_loan_id, ref_date=ref_date)


def return_loan(
    loan_id: str,
    return_date: date | str | None = None,
    *,
    db_path: Path | None = None,
) -> LoanOut:
    """Return an active loan, restoring book availability and computing overdue fine."""
    clean_loan_id = loan_id.strip()
    r_date = _parse_iso_date(return_date) if return_date is not None else date.today()

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            loan = conn.execute(
                "SELECT loan_id, book_id, borrow_date, due_date, status FROM loans WHERE vn_lower(loan_id) = vn_lower(?)",
                (clean_loan_id,),
            ).fetchone()
            if loan is None:
                raise LookupError(f"Không tìm thấy phiếu mượn '{clean_loan_id}'.")
            canonical_loan_id = str(loan["loan_id"])
            if str(loan["status"]) != "active":
                raise ValueError("Chỉ có thể chấm dứt hạn / trả sách cho phiếu đang ở trạng thái đang mượn.")

            b_date = _parse_iso_date(str(loan["borrow_date"]))
            if r_date < b_date:
                raise ValueError("Ngày trả không thể nhỏ hơn ngày mượn.")

            due = _parse_iso_date(str(loan["due_date"]))
            overdue_days = max(0, (r_date - due).days)
            fine = overdue_days * FINE_PER_DAY

            cursor = conn.execute(
                "UPDATE loans SET status = 'returned', return_date = ?, fine = ? "
                "WHERE loan_id = ? AND status = 'active'",
                (r_date.isoformat(), fine, canonical_loan_id),
            )
            if cursor.rowcount != 1:
                raise ValueError("Phiếu mượn không còn ở trạng thái đang mượn.")
            conn.execute(
                "UPDATE books SET available = MIN(total, available + 1) WHERE book_id = ?",
                (str(loan["book_id"]),),
            )
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        return _fetch_enriched_loan(conn, canonical_loan_id, ref_date=r_date)


def _send_single_overdue_reminder(
    conn: sqlite3.Connection,
    loan: LoanOut,
    *,
    note: str | None = None,
) -> LoanReminderResult:
    if loan.status != "active" or not loan.is_overdue:
        raise ValueError(
            f"Chỉ có thể gửi email nhắc hạn cho phiếu đang mượn đã quá hạn (phiếu '{loan.loan_id}')."
        )
    if not loan.member_email:
        member_label = loan.member_name or loan.member_id
        raise ValueError(
            f"Độc giả '{member_label}' ({loan.member_id}) chưa có địa chỉ email hợp lệ để gửi nhắc hạn."
        )

    book_title = loan.book_title or loan.book_id
    member_name = loan.member_name or loan.member_id

    delivery = mail_service.send_overdue_reminder_email(
        to_email=loan.member_email,
        member_name=member_name,
        loan_id=loan.loan_id,
        book_title=book_title,
        due_date=loan.due_date,
        overdue_days=loan.overdue_days,
        estimated_fine=loan.estimated_fine,
        custom_note=note,
    )

    reminded_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    conn.execute(
        "UPDATE loans SET last_reminded_at = ? WHERE loan_id = ?",
        (reminded_at, loan.loan_id),
    )
    conn.commit()

    if delivery == "smtp":
        msg = f"Đã gửi email nhắc quá hạn tới {loan.member_email}."
    else:
        msg = (
            f"Đã ghi nhận nhắc hạn tới {loan.member_email} "
            "(chế độ mô phỏng — cấu hình SMTP_USER/SMTP_PASSWORD để gửi Gmail thật)."
        )

    return LoanReminderResult(
        loan_id=loan.loan_id,
        member_id=loan.member_id,
        member_name=member_name,
        book_title=book_title,
        recipient_email=loan.member_email,
        overdue_days=loan.overdue_days,
        estimated_fine=loan.estimated_fine,
        delivery=delivery,
        reminded_at=reminded_at,
        message=msg,
    )


def send_overdue_reminder(
    loan_id: str,
    *,
    note: str | None = None,
    today: date | None = None,
    db_path: Path | None = None,
) -> LoanReminderResult:
    """Send an overdue reminder email for a single overdue active loan."""
    clean_loan_id = loan_id.strip()
    ref_date = today if today is not None else date.today()
    with get_connection(db_path) as conn:
        ensure_loan_reminder_schema(conn)
        loan = _fetch_enriched_loan(conn, clean_loan_id, ref_date=ref_date)
        return _send_single_overdue_reminder(conn, loan, note=note)


def send_bulk_overdue_reminders(
    *,
    note: str | None = None,
    today: date | None = None,
    db_path: Path | None = None,
) -> BulkReminderResponse:
    """Send overdue reminder emails for all currently overdue active loans."""
    ref_date = today if today is not None else date.today()
    with get_connection(db_path) as conn:
        ensure_auth_schema(conn)
        ensure_loan_reminder_schema(conn)
        rows = conn.execute(
            f"{_ENRICHED_LOAN_SELECT} WHERE l.status = 'active' ORDER BY l.due_date ASC, l.loan_id ASC"
        ).fetchall()
        overdue_loans = [
            loan for loan in (_row_to_loan_out(r, ref_date=ref_date) for r in rows) if loan.is_overdue
        ]

        results: list[LoanReminderResult] = []
        skipped: list[BulkReminderFailure] = []
        channels: set[str] = set()

        for loan in overdue_loans:
            try:
                res = _send_single_overdue_reminder(conn, loan, note=note)
                results.append(res)
                channels.add(res.delivery)
            except (ValueError, RuntimeError) as exc:
                skipped.append(
                    BulkReminderFailure(
                        loan_id=loan.loan_id,
                        member_name=loan.member_name or loan.member_id,
                        reason=str(exc),
                    )
                )

    if not channels:
        delivery_summary = "none"
    elif len(channels) == 1:
        delivery_summary = next(iter(channels))
    else:
        delivery_summary = "mixed"

    if not overdue_loans:
        summary_msg = "Hiện không có phiếu mượn quá hạn nào cần gửi nhắc."
    elif delivery_summary == "smtp":
        summary_msg = f"Đã gửi {len(results)}/{len(overdue_loans)} email nhắc quá hạn qua Gmail."
    elif delivery_summary == "console":
        summary_msg = (
            f"Đã ghi nhận {len(results)}/{len(overdue_loans)} nhắc hạn (chế độ mô phỏng — "
            "cấu hình SMTP_USER/SMTP_PASSWORD để gửi Gmail thật)."
        )
    elif results:
        summary_msg = f"Đã xử lý {len(results)}/{len(overdue_loans)} email nhắc quá hạn."
    else:
        summary_msg = f"Không gửi được email nào trong {len(overdue_loans)} phiếu quá hạn."

    return BulkReminderResponse(
        total_overdue=len(overdue_loans),
        sent_count=len(results),
        skipped_count=len(skipped),
        delivery=delivery_summary,  # type: ignore[arg-type]
        results=results,
        skipped=skipped,
        message=summary_msg,
    )
