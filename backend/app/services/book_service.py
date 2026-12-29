"""Pure Python business logic for book management (CRUD, search, sort, soft-delete, restore)."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from ..db import get_connection
from ..schemas.book import BookCreate, BookOut, BookUpdate

ALLOWED_SORT_COLUMNS: dict[str, str] = {
    "book_id": "book_id",
    "title": "title",
    "author": "author",
    "category": "category",
    "year": "year",
    "total": "total",
    "available": "available",
}

ALLOWED_SORT_ORDERS: dict[str, str] = {
    "asc": "ASC",
    "desc": "DESC",
}


def _row_to_book(row: sqlite3.Row) -> BookOut:
    return BookOut(
        book_id=str(row["book_id"]),
        title=str(row["title"]),
        author=str(row["author"]),
        category=str(row["category"]),
        year=int(row["year"]),
        total=int(row["total"]),
        available=int(row["available"]),
        is_deleted=bool(row["is_deleted"]),
    )


def list_books(
    *,
    q: str | None = None,
    category: str | None = None,
    only_available: bool = False,
    sort_by: str = "book_id",
    order: str = "asc",
    deleted: bool = False,
    db_path: Path | None = None,
) -> list[BookOut]:
    """List books with search, category/availability filtering, sorting, and trash toggle."""
    sort_column = ALLOWED_SORT_COLUMNS.get(sort_by)
    if sort_column is None:
        raise ValueError(
            f"Trường sắp xếp không hợp lệ: '{sort_by}'. "
            f"Cho phép: {', '.join(ALLOWED_SORT_COLUMNS.keys())}."
        )

    sort_direction = ALLOWED_SORT_ORDERS.get(order.lower())
    if sort_direction is None:
        raise ValueError("Thứ tự sắp xếp chỉ chấp nhận 'asc' hoặc 'desc'.")

    conditions: list[str] = ["is_deleted = ?"]
    params: list[Any] = [1 if deleted else 0]

    if q and q.strip():
        keyword = f"%{q.strip().casefold()}%"
        conditions.append(
            "(vn_lower(book_id) LIKE ? OR vn_lower(title) LIKE ? OR vn_lower(author) LIKE ? OR vn_lower(category) LIKE ?)"
        )
        params.extend([keyword, keyword, keyword, keyword])

    if category and category.strip():
        conditions.append("vn_lower(category) = vn_lower(?)")
        params.append(category.strip())

    if only_available:
        conditions.append("available > 0")

    where_clause = " AND ".join(conditions)
    query = (
        "SELECT book_id, title, author, category, year, total, available, is_deleted "
        f"FROM books WHERE {where_clause} ORDER BY {sort_column} {sort_direction}, book_id ASC"
    )

    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_book(row) for row in rows]


def get_book(book_id: str, *, db_path: Path | None = None) -> BookOut:
    """Fetch a single book by its book_id (case-insensitive)."""
    normalized_id = book_id.strip()
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT book_id, title, author, category, year, total, available, is_deleted "
            "FROM books WHERE vn_lower(book_id) = vn_lower(?)",
            (normalized_id,),
        ).fetchone()
    if row is None:
        raise LookupError(f"Không tìm thấy sách với mã '{normalized_id}'.")
    return _row_to_book(row)


def create_book(payload: BookCreate, *, db_path: Path | None = None) -> BookOut:
    """Create a new book while rejecting duplicate book_id values."""
    book_id = payload.book_id.strip()
    title = payload.title.strip()
    author = payload.author.strip()
    category = payload.category.strip()

    if not book_id:
        raise ValueError("Mã sách không được để trống.")
    if not title or not author or not category:
        raise ValueError("Tiêu đề, tác giả và thể loại không được để trống.")

    available = payload.total if payload.available is None else payload.available
    if available < 0 or available > payload.total:
        raise ValueError("Số bản khả dụng phải nằm trong khoảng từ 0 đến tổng số bản.")

    with get_connection(db_path) as conn:
        existing = conn.execute(
            "SELECT book_id FROM books WHERE vn_lower(book_id) = vn_lower(?)",
            (book_id,),
        ).fetchone()
        if existing is not None:
            raise ValueError(f"Mã sách '{book_id}' đã tồn tại.")

        try:
            conn.execute(
                "INSERT INTO books (book_id, title, author, category, year, total, available, is_deleted) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
                (book_id, title, author, category, payload.year, payload.total, available),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Mã sách '{book_id}' đã tồn tại.") from exc

        row = conn.execute(
            "SELECT book_id, title, author, category, year, total, available, is_deleted "
            "FROM books WHERE book_id = ?",
            (book_id,),
        ).fetchone()

    assert row is not None
    return _row_to_book(row)


def update_book(
    book_id: str,
    payload: BookUpdate,
    *,
    db_path: Path | None = None,
) -> BookOut:
    """Update an existing non-deleted book and preserve inventory invariants."""
    normalized_id = book_id.strip()
    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            existing = conn.execute(
                "SELECT book_id, title, author, category, year, total, available, is_deleted "
                "FROM books WHERE vn_lower(book_id) = vn_lower(?)",
                (normalized_id,),
            ).fetchone()
            if existing is None:
                raise LookupError(f"Không tìm thấy sách với mã '{normalized_id}'.")
            canonical_id = str(existing["book_id"])
            if bool(existing["is_deleted"]):
                raise ValueError("Không thể cập nhật sách đang nằm trong thùng rác. Hãy khôi phục trước.")

            new_title = payload.title.strip() if payload.title is not None else str(existing["title"])
            new_author = payload.author.strip() if payload.author is not None else str(existing["author"])
            new_category = payload.category.strip() if payload.category is not None else str(existing["category"])
            if not new_title or not new_author or not new_category:
                raise ValueError("Tiêu đề, tác giả và thể loại không được để trống.")

            new_year = payload.year if payload.year is not None else int(existing["year"])
            old_total = int(existing["total"])
            old_available = int(existing["available"])
            active_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM loans WHERE book_id = ? AND status = 'active'",
                (canonical_id,),
            ).fetchone()
            active_loans = int(active_row["cnt"]) if active_row is not None else 0
            borrowed_count = max(active_loans, old_total - old_available)

            new_total = payload.total if payload.total is not None else old_total
            if payload.available is not None:
                new_available = payload.available
            elif payload.total is not None:
                new_available = new_total - borrowed_count
            else:
                new_available = old_available

            if new_total < active_loans:
                raise ValueError(
                    f"Tổng số bản mới ({new_total}) nhỏ hơn số bản đang được mượn ({active_loans})."
                )
            if new_available < 0:
                raise ValueError(
                    f"Tổng số bản mới ({new_total}) nhỏ hơn số bản đang được mượn ({borrowed_count})."
                )
            if new_available > new_total:
                raise ValueError("Số bản khả dụng không được lớn hơn tổng số bản.")
            if new_total - new_available < active_loans:
                raise ValueError(
                    f"Số bản khả dụng mới ({new_available}) không hợp lệ vì đang có {active_loans} phiếu mượn hoạt động."
                )

            cursor = conn.execute(
                "UPDATE books SET title = ?, author = ?, category = ?, year = ?, total = ?, available = ? "
                "WHERE book_id = ? AND is_deleted = 0",
                (new_title, new_author, new_category, new_year, new_total, new_available, canonical_id),
            )
            if cursor.rowcount != 1:
                raise ValueError("Không thể cập nhật sách đang nằm trong thùng rác. Hãy khôi phục trước.")
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise

        row = conn.execute(
            "SELECT book_id, title, author, category, year, total, available, is_deleted "
            "FROM books WHERE book_id = ?",
            (canonical_id,),
        ).fetchone()

    assert row is not None
    return _row_to_book(row)


def soft_delete_book(book_id: str, *, db_path: Path | None = None) -> BookOut:
    """Soft-delete a book unless it has any active loans."""
    normalized_id = book_id.strip()
    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            existing = conn.execute(
                "SELECT book_id, is_deleted FROM books WHERE vn_lower(book_id) = vn_lower(?)",
                (normalized_id,),
            ).fetchone()
            if existing is None:
                raise LookupError(f"Không tìm thấy sách với mã '{normalized_id}'.")
            canonical_id = str(existing["book_id"])
            if bool(existing["is_deleted"]):
                raise ValueError(f"Sách '{canonical_id}' đã nằm trong thùng rác.")

            active_loans = conn.execute(
                "SELECT COUNT(*) AS cnt FROM loans WHERE book_id = ? AND status = 'active'",
                (canonical_id,),
            ).fetchone()
            if active_loans is not None and int(active_loans["cnt"]) > 0:
                raise ValueError(
                    f"Không thể xóa sách '{canonical_id}' vì đang có phiếu mượn hoạt động."
                )

            cursor = conn.execute(
                "UPDATE books SET is_deleted = 1 WHERE book_id = ? AND is_deleted = 0",
                (canonical_id,),
            )
            if cursor.rowcount != 1:
                raise ValueError(f"Sách '{canonical_id}' đã nằm trong thùng rác.")
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise

        row = conn.execute(
            "SELECT book_id, title, author, category, year, total, available, is_deleted "
            "FROM books WHERE book_id = ?",
            (canonical_id,),
        ).fetchone()

    assert row is not None
    return _row_to_book(row)


def restore_book(book_id: str, *, db_path: Path | None = None) -> BookOut:
    """Restore a soft-deleted book from trash."""
    normalized_id = book_id.strip()
    with get_connection(db_path) as conn:
        existing = conn.execute(
            "SELECT book_id, is_deleted FROM books WHERE vn_lower(book_id) = vn_lower(?)",
            (normalized_id,),
        ).fetchone()
        if existing is None:
            raise LookupError(f"Không tìm thấy sách với mã '{normalized_id}'.")
        canonical_id = str(existing["book_id"])
        if not bool(existing["is_deleted"]):
            raise ValueError(f"Sách '{canonical_id}' hiện không nằm trong thùng rác.")

        conn.execute(
            "UPDATE books SET is_deleted = 0 WHERE book_id = ?",
            (canonical_id,),
        )
        conn.commit()

        row = conn.execute(
            "SELECT book_id, title, author, category, year, total, available, is_deleted "
            "FROM books WHERE book_id = ?",
            (canonical_id,),
        ).fetchone()

    assert row is not None
    return _row_to_book(row)
