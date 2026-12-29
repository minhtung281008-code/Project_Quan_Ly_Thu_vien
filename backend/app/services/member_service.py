"""Pure Python business logic for member management (CRUD, soft-delete, restore, loan history)."""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path
from typing import Any, Literal, cast

from ..config import FINE_PER_DAY
from ..db import get_connection
from ..schemas.member import MemberCreate, MemberLoanOut, MemberOut, MemberUpdate


def _row_to_member(row: sqlite3.Row) -> MemberOut:
    active_loans = int(row["active_loans"]) if "active_loans" in row.keys() else 0
    return MemberOut(
        member_id=str(row["member_id"]),
        name=str(row["name"]),
        contact=str(row["contact"]),
        is_deleted=bool(row["is_deleted"]),
        active_loans=active_loans,
    )


def enrich_loan_row(row: sqlite3.Row, *, today: date | None = None) -> MemberLoanOut:
    """Convert a joined loan SQLite row into an enriched MemberLoanOut model."""
    current_day = today if today is not None else date.today()
    status_value = cast(
        Literal["pending", "active", "returned", "rejected"],
        str(row["status"]),
    )
    due_date_str = str(row["due_date"])
    fine_value = int(row["fine"])

    overdue_days = 0
    is_overdue = False
    estimated_fine = fine_value

    if status_value == "active":
        try:
            due_dt = date.fromisoformat(due_date_str)
            overdue_days = max(0, (current_day - due_dt).days)
        except ValueError:
            overdue_days = 0
        is_overdue = overdue_days > 0
        estimated_fine = overdue_days * FINE_PER_DAY
    elif status_value in ("pending", "rejected"):
        estimated_fine = 0

    keys = row.keys()
    book_title = str(row["book_title"]) if "book_title" in keys and row["book_title"] is not None else None
    member_name = str(row["member_name"]) if "member_name" in keys and row["member_name"] is not None else None

    return MemberLoanOut(
        loan_id=str(row["loan_id"]),
        book_id=str(row["book_id"]),
        member_id=str(row["member_id"]),
        borrow_date=str(row["borrow_date"]),
        due_date=due_date_str,
        return_date=str(row["return_date"]) if row["return_date"] is not None else None,
        renew_count=int(row["renew_count"]),
        fine=fine_value,
        status=status_value,
        book_title=book_title,
        member_name=member_name,
        is_overdue=is_overdue,
        overdue_days=overdue_days,
        estimated_fine=estimated_fine,
    )


def list_members(
    *,
    q: str | None = None,
    deleted: bool = False,
    db_path: Path | None = None,
) -> list[MemberOut]:
    """List library members with optional search keyword and trash toggle."""
    conditions: list[str] = ["m.is_deleted = ?"]
    params: list[Any] = [1 if deleted else 0]

    if q and q.strip():
        keyword = f"%{q.strip().casefold()}%"
        conditions.append(
            "(vn_lower(m.member_id) LIKE ? OR vn_lower(m.name) LIKE ? OR vn_lower(m.contact) LIKE ?)"
        )
        params.extend([keyword, keyword, keyword])

    where_clause = " AND ".join(conditions)
    query = (
        "SELECT m.member_id, m.name, m.contact, m.is_deleted, "
        "COUNT(l.loan_id) AS active_loans "
        "FROM members m "
        "LEFT JOIN loans l ON l.member_id = m.member_id AND l.status = 'active' "
        f"WHERE {where_clause} "
        "GROUP BY m.member_id, m.name, m.contact, m.is_deleted "
        "ORDER BY m.member_id ASC"
    )

    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_member(row) for row in rows]


def get_member(member_id: str, *, db_path: Path | None = None) -> MemberOut:
    """Fetch a single member by member_id (case-insensitive)."""
    normalized_id = member_id.strip()
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT m.member_id, m.name, m.contact, m.is_deleted, "
            "COUNT(l.loan_id) AS active_loans "
            "FROM members m "
            "LEFT JOIN loans l ON l.member_id = m.member_id AND l.status = 'active' "
            "WHERE vn_lower(m.member_id) = vn_lower(?) "
            "GROUP BY m.member_id, m.name, m.contact, m.is_deleted",
            (normalized_id,),
        ).fetchone()
    if row is None:
        raise LookupError(f"Không tìm thấy bạn đọc với mã '{normalized_id}'.")
    return _row_to_member(row)


def create_member(payload: MemberCreate, *, db_path: Path | None = None) -> MemberOut:
    """Create a new library member while rejecting duplicate member_id values."""
    member_id = payload.member_id.strip()
    name = payload.name.strip()
    contact = payload.contact.strip()

    if not member_id:
        raise ValueError("Mã bạn đọc không được để trống.")
    if not name:
        raise ValueError("Tên bạn đọc không được để trống.")
    if not contact:
        raise ValueError("Thông tin liên hệ không được để trống.")

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            existing = conn.execute(
                "SELECT member_id FROM members WHERE vn_lower(member_id) = vn_lower(?)",
                (member_id,),
            ).fetchone()
            if existing is not None:
                raise ValueError(f"Mã bạn đọc '{member_id}' đã tồn tại.")

            conn.execute(
                "INSERT INTO members (member_id, name, contact, is_deleted) VALUES (?, ?, ?, 0)",
                (member_id, name, contact),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            if conn.in_transaction:
                conn.rollback()
            raise ValueError(f"Mã bạn đọc '{member_id}' đã tồn tại.") from exc
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise

        row = conn.execute(
            "SELECT member_id, name, contact, is_deleted, 0 AS active_loans "
            "FROM members WHERE member_id = ?",
            (member_id,),
        ).fetchone()

    assert row is not None
    return _row_to_member(row)


def update_member(
    member_id: str,
    payload: MemberUpdate,
    *,
    db_path: Path | None = None,
) -> MemberOut:
    """Update an existing non-deleted library member."""
    normalized_id = member_id.strip()
    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            existing = conn.execute(
                "SELECT member_id, name, contact, is_deleted FROM members WHERE vn_lower(member_id) = vn_lower(?)",
                (normalized_id,),
            ).fetchone()
            if existing is None:
                raise LookupError(f"Không tìm thấy bạn đọc với mã '{normalized_id}'.")
            canonical_id = str(existing["member_id"])
            if bool(existing["is_deleted"]):
                raise ValueError(
                    "Không thể cập nhật bạn đọc đang nằm trong thùng rác. Hãy khôi phục trước."
                )

            new_name = payload.name.strip() if payload.name is not None else str(existing["name"])
            new_contact = (
                payload.contact.strip() if payload.contact is not None else str(existing["contact"])
            )
            if not new_name:
                raise ValueError("Tên bạn đọc không được để trống.")
            if not new_contact:
                raise ValueError("Thông tin liên hệ không được để trống.")

            cursor = conn.execute(
                "UPDATE members SET name = ?, contact = ? WHERE member_id = ? AND is_deleted = 0",
                (new_name, new_contact, canonical_id),
            )
            if cursor.rowcount != 1:
                raise ValueError(
                    "Không thể cập nhật bạn đọc đang nằm trong thùng rác. Hãy khôi phục trước."
                )
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise

        row = conn.execute(
            "SELECT m.member_id, m.name, m.contact, m.is_deleted, "
            "COUNT(l.loan_id) AS active_loans "
            "FROM members m "
            "LEFT JOIN loans l ON l.member_id = m.member_id AND l.status = 'active' "
            "WHERE m.member_id = ? "
            "GROUP BY m.member_id, m.name, m.contact, m.is_deleted",
            (canonical_id,),
        ).fetchone()

    assert row is not None
    return _row_to_member(row)


def soft_delete_member(member_id: str, *, db_path: Path | None = None) -> MemberOut:
    """Soft-delete a member unless they have any active (unreturned) loans."""
    normalized_id = member_id.strip()
    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            existing = conn.execute(
                "SELECT member_id, is_deleted FROM members WHERE vn_lower(member_id) = vn_lower(?)",
                (normalized_id,),
            ).fetchone()
            if existing is None:
                raise LookupError(f"Không tìm thấy bạn đọc với mã '{normalized_id}'.")
            canonical_id = str(existing["member_id"])
            if bool(existing["is_deleted"]):
                raise ValueError(f"Bạn đọc '{canonical_id}' đã nằm trong thùng rác.")

            active_loans = conn.execute(
                "SELECT COUNT(*) AS cnt FROM loans WHERE member_id = ? AND status = 'active'",
                (canonical_id,),
            ).fetchone()
            if active_loans is not None and int(active_loans["cnt"]) > 0:
                raise ValueError(
                    f"Không thể xóa bạn đọc '{canonical_id}' vì vẫn còn phiếu mượn chưa trả."
                )

            cursor = conn.execute(
                "UPDATE members SET is_deleted = 1 WHERE member_id = ? AND is_deleted = 0",
                (canonical_id,),
            )
            if cursor.rowcount != 1:
                raise ValueError(f"Bạn đọc '{canonical_id}' đã nằm trong thùng rác.")
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise

        row = conn.execute(
            "SELECT member_id, name, contact, is_deleted, 0 AS active_loans "
            "FROM members WHERE member_id = ?",
            (canonical_id,),
        ).fetchone()

    assert row is not None
    return _row_to_member(row)


def restore_member(member_id: str, *, db_path: Path | None = None) -> MemberOut:
    """Restore a soft-deleted member from trash."""
    normalized_id = member_id.strip()
    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            existing = conn.execute(
                "SELECT member_id, is_deleted FROM members WHERE vn_lower(member_id) = vn_lower(?)",
                (normalized_id,),
            ).fetchone()
            if existing is None:
                raise LookupError(f"Không tìm thấy bạn đọc với mã '{normalized_id}'.")
            canonical_id = str(existing["member_id"])
            if not bool(existing["is_deleted"]):
                raise ValueError(f"Bạn đọc '{canonical_id}' hiện không nằm trong thùng rác.")

            cursor = conn.execute(
                "UPDATE members SET is_deleted = 0 WHERE member_id = ? AND is_deleted = 1",
                (canonical_id,),
            )
            if cursor.rowcount != 1:
                raise ValueError(f"Bạn đọc '{canonical_id}' hiện không nằm trong thùng rác.")
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise

        row = conn.execute(
            "SELECT m.member_id, m.name, m.contact, m.is_deleted, "
            "COUNT(l.loan_id) AS active_loans "
            "FROM members m "
            "LEFT JOIN loans l ON l.member_id = m.member_id AND l.status = 'active' "
            "WHERE m.member_id = ? "
            "GROUP BY m.member_id, m.name, m.contact, m.is_deleted",
            (canonical_id,),
        ).fetchone()

    assert row is not None
    return _row_to_member(row)


def get_member_loans(
    member_id: str,
    *,
    today: date | None = None,
    db_path: Path | None = None,
) -> list[MemberLoanOut]:
    """Return full loan history for a specific member joined with book title."""
    normalized_id = member_id.strip()
    with get_connection(db_path) as conn:
        member_row = conn.execute(
            "SELECT member_id FROM members WHERE vn_lower(member_id) = vn_lower(?)",
            (normalized_id,),
        ).fetchone()
        if member_row is None:
            raise LookupError(f"Không tìm thấy bạn đọc với mã '{normalized_id}'.")
        canonical_id = str(member_row["member_id"])

        rows = conn.execute(
            "SELECT l.loan_id, l.book_id, l.member_id, l.borrow_date, l.due_date, "
            "l.return_date, l.renew_count, l.fine, l.status, "
            "b.title AS book_title, m.name AS member_name "
            "FROM loans l "
            "LEFT JOIN books b ON b.book_id = l.book_id "
            "LEFT JOIN members m ON m.member_id = l.member_id "
            "WHERE l.member_id = ? "
            "ORDER BY l.borrow_date DESC, l.loan_id DESC",
            (canonical_id,),
        ).fetchall()

    return [enrich_loan_row(row, today=today) for row in rows]
