"""Pure Python business logic for Reader Portal loan listing and borrow requests."""

from __future__ import annotations

import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from ..config import LOAN_DAYS, MAX_ACTIVE_LOANS
from ..db import get_connection
from ..schemas.member import MemberLoanOut
from .member_service import enrich_loan_row

_LOAN_ID_PATTERN = re.compile(r"^L(\d+)$", re.IGNORECASE)


def _generate_next_loan_id(conn: sqlite3.Connection) -> str:
    """Generate the next sequential loan_id (L001, L002, ...)."""
    rows = conn.execute("SELECT loan_id FROM loans").fetchall()
    max_num = 0
    existing_ids: set[str] = set()
    for row in rows:
        lid = str(row["loan_id"])
        existing_ids.add(lid.upper())
        match = _LOAN_ID_PATTERN.match(lid)
        if match:
            max_num = max(max_num, int(match.group(1)))

    next_num = max_num + 1
    while True:
        candidate = f"L{next_num:03d}"
        if candidate.upper() not in existing_ids:
            return candidate
        next_num += 1


def list_my_loans(
    member_id: str,
    *,
    today: date | None = None,
    db_path: Path | None = None,
) -> list[MemberLoanOut]:
    """List personal loans for the logged-in reader enriched with book title and fine estimate."""
    normalized_member_id = member_id.strip()
    if not normalized_member_id:
        raise ValueError("Tài khoản bạn đọc chưa được liên kết mã bạn đọc.")

    with get_connection(db_path) as conn:
        member_row = conn.execute(
            "SELECT member_id FROM members WHERE vn_lower(member_id) = vn_lower(?)",
            (normalized_member_id,),
        ).fetchone()
        if member_row is None:
            raise LookupError(f"Không tìm thấy bạn đọc với mã '{normalized_member_id}'.")
        canonical_member_id = str(member_row["member_id"])

        rows = conn.execute(
            "SELECT l.loan_id, l.book_id, l.member_id, l.borrow_date, l.due_date, "
            "l.return_date, l.renew_count, l.fine, l.status, "
            "b.title AS book_title, m.name AS member_name "
            "FROM loans l "
            "LEFT JOIN books b ON b.book_id = l.book_id "
            "LEFT JOIN members m ON m.member_id = l.member_id "
            "WHERE l.member_id = ? "
            "ORDER BY l.borrow_date DESC, l.loan_id DESC",
            (canonical_member_id,),
        ).fetchall()

    return [enrich_loan_row(row, today=today) for row in rows]


def request_loan(
    member_id: str,
    book_id: str,
    *,
    today: date | None = None,
    db_path: Path | None = None,
) -> MemberLoanOut:
    """Create a pending borrow request for a reader after checking book and loan-limit rules."""
    normalized_member_id = member_id.strip()
    normalized_book_id = book_id.strip()
    if not normalized_member_id:
        raise ValueError("Tài khoản bạn đọc chưa được liên kết mã bạn đọc.")
    if not normalized_book_id:
        raise ValueError("Mã sách không được để trống.")

    borrow_day = today if today is not None else date.today()
    due_day = borrow_day + timedelta(days=LOAN_DAYS)

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            member_row = conn.execute(
                "SELECT member_id, name, is_deleted FROM members WHERE vn_lower(member_id) = vn_lower(?)",
                (normalized_member_id,),
            ).fetchone()
            if member_row is None:
                raise LookupError(f"Không tìm thấy bạn đọc với mã '{normalized_member_id}'.")
            canonical_member_id = str(member_row["member_id"])
            if bool(member_row["is_deleted"]):
                raise ValueError("Tài khoản bạn đọc đã bị tạm khóa, không thể đặt mượn sách.")

            book_row = conn.execute(
                "SELECT book_id, title, available, is_deleted FROM books WHERE vn_lower(book_id) = vn_lower(?)",
                (normalized_book_id,),
            ).fetchone()
            if book_row is None:
                raise LookupError(f"Không tìm thấy sách với mã '{normalized_book_id}'.")
            canonical_book_id = str(book_row["book_id"])
            if bool(book_row["is_deleted"]):
                raise ValueError(f"Sách '{canonical_book_id}' hiện không khả dụng để đặt mượn.")
            if int(book_row["available"]) <= 0:
                raise ValueError(f"Sách '{canonical_book_id}' hiện đã hết bản khả dụng.")

            quota_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM loans "
                "WHERE member_id = ? AND status IN ('active', 'pending')",
                (canonical_member_id,),
            ).fetchone()
            current_count = int(quota_row["cnt"]) if quota_row is not None else 0
            if current_count >= MAX_ACTIVE_LOANS:
                raise ValueError(
                    f"Bạn đã đạt giới hạn tối đa {MAX_ACTIVE_LOANS} phiếu mượn hoặc đang chờ duyệt."
                )

            loan_id = _generate_next_loan_id(conn)
            conn.execute(
                "INSERT INTO loans "
                "(loan_id, book_id, member_id, borrow_date, due_date, return_date, renew_count, fine, status) "
                "VALUES (?, ?, ?, ?, ?, NULL, 0, 0, 'pending')",
                (
                    loan_id,
                    canonical_book_id,
                    canonical_member_id,
                    borrow_day.isoformat(),
                    due_day.isoformat(),
                ),
            )
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise

        row = conn.execute(
            "SELECT l.loan_id, l.book_id, l.member_id, l.borrow_date, l.due_date, "
            "l.return_date, l.renew_count, l.fine, l.status, "
            "b.title AS book_title, m.name AS member_name "
            "FROM loans l "
            "LEFT JOIN books b ON b.book_id = l.book_id "
            "LEFT JOIN members m ON m.member_id = l.member_id "
            "WHERE l.loan_id = ?",
            (loan_id,),
        ).fetchone()

    assert row is not None
    return enrich_loan_row(row, today=borrow_day)
