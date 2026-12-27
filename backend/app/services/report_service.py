"""Pure-Python reporting service: Dashboard KPIs, CSV export, and .txt/.dat snapshots."""

from __future__ import annotations

import csv
import io
import os
import pickle
import tempfile
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

from ..config import EXPORT_DIR, FINE_PER_DAY, PROJECT_ROOT
from ..db import get_connection
from ..schemas.loan import (
    DashboardStats,
    SnapshotResponse,
    StatsCategoryPoint,
    StatsDailyPoint,
)
from .loan_service import list_loans


def get_export_dir() -> Path:
    """Return the active snapshot export directory, respecting runtime EXPORT_DIR overrides."""
    env_override = os.environ.get("EXPORT_DIR")
    if env_override and env_override.strip():
        raw = Path(env_override.strip())
        return raw if raw.is_absolute() else (PROJECT_ROOT / raw).resolve()
    return EXPORT_DIR


def _parse_iso_date(raw: str) -> date:
    return date.fromisoformat(raw.strip()[:10])


def get_dashboard_stats(
    *,
    today: date | None = None,
    db_path: Path | None = None,
) -> DashboardStats:
    """Compute librarian dashboard KPIs, daily borrow/return trends, and category breakdown."""
    ref_date = today if today is not None else date.today()

    with get_connection(db_path) as conn:
        book_agg = conn.execute(
            "SELECT "
            "COUNT(*) AS total_books, "
            "COALESCE(SUM(total), 0) AS total_copies, "
            "COALESCE(SUM(available), 0) AS available_copies "
            "FROM books WHERE is_deleted = 0"
        ).fetchone()
        total_books = int(book_agg["total_books"]) if book_agg is not None else 0
        total_copies = int(book_agg["total_copies"]) if book_agg is not None else 0
        available_copies = int(book_agg["available_copies"]) if book_agg is not None else 0

        member_agg = conn.execute(
            "SELECT COUNT(*) AS total_members FROM members WHERE is_deleted = 0"
        ).fetchone()
        total_members = int(member_agg["total_members"]) if member_agg is not None else 0

        loan_rows = conn.execute(
            "SELECT borrow_date, due_date, return_date, fine, status FROM loans"
        ).fetchall()

        category_rows = conn.execute(
            "SELECT category, COUNT(*) AS count, COALESCE(SUM(available), 0) AS available "
            "FROM books WHERE is_deleted = 0 "
            "GROUP BY category ORDER BY count DESC, category ASC"
        ).fetchall()

    active_loans = 0
    pending_loans = 0
    overdue_loans = 0
    collected_fine = 0
    estimated_fine = 0
    daily_borrowed: dict[str, int] = defaultdict(int)
    daily_returned: dict[str, int] = defaultdict(int)

    for row in loan_rows:
        status_val = str(row["status"])
        if status_val == "pending":
            pending_loans += 1
        elif status_val == "active":
            active_loans += 1
            b_date = str(row["borrow_date"])[:10]
            daily_borrowed[b_date] += 1
            due = _parse_iso_date(str(row["due_date"]))
            overdue_days = max(0, (ref_date - due).days)
            if overdue_days > 0:
                overdue_loans += 1
                estimated_fine += overdue_days * FINE_PER_DAY
        elif status_val == "returned":
            collected_fine += int(row["fine"])
            b_date = str(row["borrow_date"])[:10]
            daily_borrowed[b_date] += 1
            if row["return_date"] is not None:
                r_date = str(row["return_date"])[:10]
                daily_returned[r_date] += 1

    all_dates = sorted(set(daily_borrowed.keys()) | set(daily_returned.keys()))
    recent_dates = all_dates[-14:]
    daily_trends = [
        StatsDailyPoint(
            date=day_str,
            borrowed=daily_borrowed.get(day_str, 0),
            returned=daily_returned.get(day_str, 0),
        )
        for day_str in recent_dates
    ]

    categories = [
        StatsCategoryPoint(
            category=str(row["category"]),
            count=int(row["count"]),
            available=int(row["available"]),
        )
        for row in category_rows
    ]

    return DashboardStats(
        total_books=total_books,
        total_copies=total_copies,
        available_copies=available_copies,
        total_members=total_members,
        active_loans=active_loans,
        pending_loans=pending_loans,
        overdue_loans=overdue_loans,
        collected_fine=collected_fine,
        estimated_fine=estimated_fine,
        daily_trends=daily_trends,
        categories=categories,
    )


_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@")


def _neutralize_csv_cell(value: object) -> object:
    """Prevent Excel/Calc formula injection by prefixing risky string cells with a quote."""
    if not isinstance(value, str):
        return value
    if value.startswith(("\t", "\r")):
        return f"'{value}"
    stripped = value.lstrip(" \t\r\n")
    if stripped.startswith(_CSV_FORMULA_PREFIXES):
        return f"'{value}"
    return value


def export_loans_csv(
    *,
    today: date | None = None,
    db_path: Path | None = None,
) -> str:
    """Export all loans as a UTF-8-BOM CSV string suitable for Excel."""
    loans = list_loans(status="all", today=today, db_path=db_path)

    buffer = io.StringIO()
    buffer.write("\ufeff")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "loan_id",
            "book_id",
            "book_title",
            "member_id",
            "member_name",
            "borrow_date",
            "due_date",
            "return_date",
            "renew_count",
            "status",
            "display_status",
            "overdue_days",
            "fine",
            "estimated_fine",
        ]
    )
    for loan in loans:
        writer.writerow(
            [
                _neutralize_csv_cell(loan.loan_id),
                _neutralize_csv_cell(loan.book_id),
                _neutralize_csv_cell(loan.book_title or ""),
                _neutralize_csv_cell(loan.member_id),
                _neutralize_csv_cell(loan.member_name or ""),
                _neutralize_csv_cell(loan.borrow_date),
                _neutralize_csv_cell(loan.due_date),
                _neutralize_csv_cell(loan.return_date or ""),
                loan.renew_count,
                _neutralize_csv_cell(loan.status),
                _neutralize_csv_cell(loan.display_status),
                loan.overdue_days,
                loan.fine,
                loan.estimated_fine,
            ]
        )
    return buffer.getvalue()


def _atomic_write_bytes(target_path: Path, payload: bytes) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(target_path.parent),
        prefix=f".{target_path.name}.",
        suffix=".tmp",
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def write_snapshot(
    *,
    export_dir: Path | None = None,
    db_path: Path | None = None,
) -> SnapshotResponse:
    """Atomically write data/books.txt (UTF-8) and data/loans.dat (pickle)."""
    target_dir = export_dir if export_dir is not None else get_export_dir()
    target_dir.mkdir(parents=True, exist_ok=True)

    with get_connection(db_path) as conn:
        book_rows = conn.execute(
            "SELECT book_id, title, author, category, year, total, available, is_deleted "
            "FROM books ORDER BY book_id ASC"
        ).fetchall()
        loan_rows = conn.execute(
            "SELECT loan_id, book_id, member_id, borrow_date, due_date, return_date, "
            "renew_count, fine, status "
            "FROM loans ORDER BY loan_id ASC"
        ).fetchall()

    books_lines = [
        "book_id | title | author | category | year | total | available | is_deleted"
    ]
    for row in book_rows:
        books_lines.append(
            f"{row['book_id']} | {row['title']} | {row['author']} | {row['category']} | "
            f"{row['year']} | {row['total']} | {row['available']} | {row['is_deleted']}"
        )
    books_bytes = ("\n".join(books_lines) + "\n").encode("utf-8")

    loans_records: list[dict[str, Any]] = [
        {
            "loan_id": str(row["loan_id"]),
            "book_id": str(row["book_id"]),
            "member_id": str(row["member_id"]),
            "borrow_date": str(row["borrow_date"]),
            "due_date": str(row["due_date"]),
            "return_date": str(row["return_date"]) if row["return_date"] is not None else None,
            "renew_count": int(row["renew_count"]),
            "fine": int(row["fine"]),
            "status": str(row["status"]),
        }
        for row in loan_rows
    ]
    loans_bytes = pickle.dumps(loans_records, protocol=pickle.HIGHEST_PROTOCOL)

    books_path = target_dir / "books.txt"
    loans_path = target_dir / "loans.dat"

    _atomic_write_bytes(books_path, books_bytes)
    _atomic_write_bytes(loans_path, loans_bytes)

    return SnapshotResponse(
        message=(
            f"Đã xuất snapshot {len(book_rows)} đầu sách ra {books_path.name} "
            f"và {len(loans_records)} phiếu mượn ra {loans_path.name}."
        ),
        books_file=books_path.name,
        loans_file=loans_path.name,
        files=[books_path.name, loans_path.name],
    )
