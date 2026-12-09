"""Pure-Python business logic for loan workflow (borrow, approve/reject, renew, return)."""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path

from ..config import FINE_PER_DAY, LOAN_DAYS, MAX_ACTIVE_LOANS, RENEW_DAYS
from ..db import get_connection
from ..schemas.loan import LoanDisplayStatus, LoanOut, LoanStatus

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
    b.title AS book_title,
    m.name AS member_name
FROM loans l
LEFT JOIN books b ON l.book_id = b.book_id
LEFT JOIN members m ON l.member_id = m.member_id
"""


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
        is_overdue=is_overdue,
        overdue_days=overdue_days,
        estimated_fine=estimated_fine,
    )


def _fetch_enriched_loan(
    conn: sqlite3.Connection,
    loan_id: str,
    ref_date: date | None = None,
) -> LoanOut:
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
        book = conn.execute(
            "SELECT book_id, available, is_deleted FROM books WHERE book_id = ?",
            (clean_book_id,),
        ).fetchone()
        if book is None:
            raise LookupError(f"Không tìm thấy sách '{clean_book_id}'.")
        if int(book["is_deleted"]) != 0:
            raise ValueError(f"Sách '{clean_book_id}' đã bị xóa, không thể cho mượn.")
        if int(book["available"]) <= 0:
            raise ValueError(f"Sách '{clean_book_id}' hiện đã hết bản khả dụng.")

        member = conn.execute(
            "SELECT member_id, is_deleted FROM members WHERE member_id = ?",
            (clean_member_id,),
        ).fetchone()
        if member is None:
            raise LookupError(f"Không tìm thấy bạn đọc '{clean_member_id}'.")
        if int(member["is_deleted"]) != 0:
            raise ValueError(f"Bạn đọc '{clean_member_id}' đã bị xóa, không thể mượn sách.")

        active_row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM loans WHERE member_id = ? AND status = 'active'",
            (clean_member_id,),
        ).fetchone()
        active_count = int(active_row["cnt"]) if active_row is not None else 0
        if active_count >= MAX_ACTIVE_LOANS:
            raise ValueError(
                f"Bạn đọc '{clean_member_id}' đã đạt giới hạn tối đa "
                f"{MAX_ACTIVE_LOANS} phiếu đang mượn."
            )

        loan_id = _generate_loan_id(conn)
        conn.execute(
            "INSERT INTO loans "
            "(loan_id, book_id, member_id, borrow_date, due_date, return_date, renew_count, fine, status) "
            "VALUES (?, ?, ?, ?, ?, NULL, 0, 0, 'active')",
            (loan_id, clean_book_id, clean_member_id, b_date.isoformat(), d_date.isoformat()),
        )
        conn.execute(
            "UPDATE books SET available = available - 1 WHERE book_id = ?",
            (clean_book_id,),
        )
        conn.commit()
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
        loan = conn.execute(
            "SELECT loan_id, book_id, member_id, status FROM loans WHERE loan_id = ?",
            (clean_loan_id,),
        ).fetchone()
        if loan is None:
            raise LookupError(f"Không tìm thấy phiếu mượn '{clean_loan_id}'.")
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

        conn.execute(
            "UPDATE loans SET status = 'active', borrow_date = ?, due_date = ? WHERE loan_id = ?",
            (ref_date.isoformat(), due_date.isoformat(), clean_loan_id),
        )
        conn.execute(
            "UPDATE books SET available = available - 1 WHERE book_id = ?",
            (book_id,),
        )
        conn.commit()
        return _fetch_enriched_loan(conn, clean_loan_id, ref_date=ref_date)


def reject_loan(
    loan_id: str,
    *,
    db_path: Path | None = None,
) -> LoanOut:
    """Reject a pending loan request without modifying book inventory."""
    clean_loan_id = loan_id.strip()

    with get_connection(db_path) as conn:
        loan = conn.execute(
            "SELECT loan_id, status FROM loans WHERE loan_id = ?",
            (clean_loan_id,),
        ).fetchone()
        if loan is None:
            raise LookupError(f"Không tìm thấy phiếu mượn '{clean_loan_id}'.")
        if str(loan["status"]) != "pending":
            raise ValueError(
                f"Chỉ có thể từ chối phiếu đang chờ duyệt (trạng thái hiện tại: '{loan['status']}')."
            )

        conn.execute(
            "UPDATE loans SET status = 'rejected' WHERE loan_id = ?",
            (clean_loan_id,),
        )
        conn.commit()
        return _fetch_enriched_loan(conn, clean_loan_id)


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
        loan = conn.execute(
            "SELECT loan_id, member_id, due_date, renew_count, status FROM loans WHERE loan_id = ?",
            (clean_loan_id,),
        ).fetchone()
        if loan is None:
            raise LookupError(f"Không tìm thấy phiếu mượn '{clean_loan_id}'.")

        if requester_role == "reader" and str(loan["member_id"]) != (requester_member_id or ""):
            raise PermissionError("Bạn đọc chỉ được phép gia hạn phiếu mượn của chính mình.")

        if str(loan["status"]) != "active":
            raise ValueError("Chỉ có thể gia hạn phiếu đang ở trạng thái đang mượn.")

        if int(loan["renew_count"]) >= 1:
            raise ValueError("Phiếu mượn đã đạt số lần gia hạn tối đa (1 lần).")

        current_due = _parse_iso_date(str(loan["due_date"]))
        if ref_date > current_due:
            raise ValueError("Không thể gia hạn phiếu mượn đã quá hạn trả.")

        new_due = current_due + timedelta(days=RENEW_DAYS)
        conn.execute(
            "UPDATE loans SET due_date = ?, renew_count = renew_count + 1 WHERE loan_id = ?",
            (new_due.isoformat(), clean_loan_id),
        )
        conn.commit()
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
        loan = conn.execute(
            "SELECT loan_id, book_id, borrow_date, due_date, status FROM loans WHERE loan_id = ?",
            (clean_loan_id,),
        ).fetchone()
        if loan is None:
            raise LookupError(f"Không tìm thấy phiếu mượn '{clean_loan_id}'.")
        if str(loan["status"]) != "active":
            raise ValueError("Chỉ có thể chấm dứt hạn / trả sách cho phiếu đang ở trạng thái đang mượn.")

        b_date = _parse_iso_date(str(loan["borrow_date"]))
        if r_date < b_date:
            raise ValueError("Ngày trả không thể nhỏ hơn ngày mượn.")

        due = _parse_iso_date(str(loan["due_date"]))
        overdue_days = max(0, (r_date - due).days)
        fine = overdue_days * FINE_PER_DAY

        conn.execute(
            "UPDATE loans SET status = 'returned', return_date = ?, fine = ? WHERE loan_id = ?",
            (r_date.isoformat(), fine, clean_loan_id),
        )
        conn.execute(
            "UPDATE books SET available = MIN(total, available + 1) WHERE book_id = ?",
            (str(loan["book_id"]),),
        )
        conn.commit()
        return _fetch_enriched_loan(conn, clean_loan_id, ref_date=r_date)
