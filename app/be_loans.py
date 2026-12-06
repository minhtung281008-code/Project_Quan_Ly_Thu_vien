"""[BE - Minh] Nghiệp vụ Mượn/Trả sách, tính phạt trả trễ & thống kê."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from app import config
from app.be_book_storage import load_books, save_books
from app.be_loan_storage import load_loans, save_loans
from app.models import LoanCreate, LoanRecord


def _next_loan_id(loans: List[LoanRecord]) -> str:
    max_num = 0
    for loan in loans:
        if loan.loan_id.startswith("PM") and loan.loan_id[2:].isdigit():
            max_num = max(max_num, int(loan.loan_id[2:]))
    return f"PM{max_num + 1:03d}"


def _calculate_overdue_days(due_iso: str, check_date: date) -> int:
    due = date.fromisoformat(due_iso)
    return max(0, (check_date - due).days)


def borrow_book(
    payload: LoanCreate,
    books_path: Optional[Path] = None,
    loans_path: Optional[Path] = None,
) -> LoanRecord:
    """Tạo phiếu mượn mới, giảm available của sách và lưu cả .txt & .dat."""
    b_path = books_path or config.BOOKS_PATH
    l_path = loans_path or config.LOANS_PATH
    books = load_books(b_path)
    loans = load_loans(l_path)

    book_idx = next(
        (i for i, b in enumerate(books) if b.book_id == payload.book_id), -1
    )
    if book_idx == -1:
        raise LookupError(f"Không tìm thấy sách có mã '{payload.book_id}'.")

    book = books[book_idx]
    if book.is_deleted == 1:
        raise ValueError(f"Sách '{book.book_id}' đang trong thùng rác, không thể mượn.")
    if book.available <= 0:
        raise ValueError(f"Sách '{book.title}' hiện đã hết bản khả dụng.")

    reader_key = payload.reader_name.strip().lower()
    active_for_reader = sum(
        1
        for l in loans
        if l.return_date is None and l.reader_name.strip().lower() == reader_key
    )
    if active_for_reader >= config.MAX_ACTIVE_LOANS_PER_READER:
        raise ValueError(
            f"Độc giả '{payload.reader_name}' đã mượn tối đa {config.MAX_ACTIVE_LOANS_PER_READER} cuốn chưa trả."
        )

    b_date = (
        date.fromisoformat(payload.borrow_date)
        if payload.borrow_date
        else date.today()
    )
    d_date = b_date + timedelta(days=config.LOAN_DAYS)

    new_loan = LoanRecord(
        loan_id=_next_loan_id(loans),
        book_id=book.book_id,
        book_title=book.title,
        reader_name=payload.reader_name,
        borrow_date=b_date.isoformat(),
        due_date=d_date.isoformat(),
        return_date=None,
        fine=0,
    )

    books[book_idx] = book.model_copy(update={"available": book.available - 1})
    loans.append(new_loan)

    save_books(books, b_path)
    save_loans(loans, l_path)
    return new_loan


def return_book(
    loan_id: str,
    return_date_str: Optional[str] = None,
    books_path: Optional[Path] = None,
    loans_path: Optional[Path] = None,
) -> LoanRecord:
    """Đánh dấu đã trả sách, tính tiền phạt quá hạn và hoàn trả số lượng."""
    b_path = books_path or config.BOOKS_PATH
    l_path = loans_path or config.LOANS_PATH
    target = loan_id.strip().upper()
    loans = load_loans(l_path)
    books = load_books(b_path)

    loan_idx = next((i for i, l in enumerate(loans) if l.loan_id == target), -1)
    if loan_idx == -1:
        raise LookupError(f"Không tìm thấy phiếu mượn '{target}'.")

    loan = loans[loan_idx]
    if loan.return_date is not None:
        raise ValueError(f"Phiếu mượn '{target}' đã được trả trước đó.")

    r_date = (
        date.fromisoformat(return_date_str) if return_date_str else date.today()
    )
    b_date = date.fromisoformat(loan.borrow_date)
    if r_date < b_date:
        raise ValueError("Ngày trả không thể nhỏ hơn ngày mượn.")

    overdue_days = _calculate_overdue_days(loan.due_date, r_date)
    fine = overdue_days * config.FINE_PER_DAY

    updated_loan = loan.model_copy(
        update={"return_date": r_date.isoformat(), "fine": fine}
    )
    loans[loan_idx] = updated_loan

    for idx, book in enumerate(books):
        if book.book_id == loan.book_id:
            books[idx] = book.model_copy(
                update={"available": min(book.total, book.available + 1)}
            )
            break

    save_books(books, b_path)
    save_loans(loans, l_path)
    return updated_loan


def list_loans_enriched(
    status: str = "all",
    loans_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Trả về danh sách phiếu mượn kèm trạng thái quá hạn và phạt dự kiến."""
    today = date.today()
    loans = load_loans(loans_path or config.LOANS_PATH)
    enriched: List[Dict[str, Any]] = []

    for loan in reversed(loans):
        is_returned = loan.return_date is not None
        if is_returned:
            overdue_days = _calculate_overdue_days(
                loan.due_date, date.fromisoformat(loan.return_date)  # type: ignore[arg-type]
            )
            estimated_fine = loan.fine
            loan_status = "returned"
        else:
            overdue_days = _calculate_overdue_days(loan.due_date, today)
            estimated_fine = overdue_days * config.FINE_PER_DAY
            loan_status = "overdue" if overdue_days > 0 else "active"

        if status != "all" and loan_status != status:
            continue

        item = loan.model_dump()
        item["status"] = loan_status
        item["overdue_days"] = overdue_days
        item["estimated_fine"] = estimated_fine
        enriched.append(item)

    return enriched


def compute_stats(
    books_path: Optional[Path] = None,
    loans_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Tổng hợp số liệu dashboard thư viện."""
    books = load_books(books_path or config.BOOKS_PATH)
    loans = load_loans(loans_path or config.LOANS_PATH)
    today = date.today()

    active_books = [b for b in books if b.is_deleted == 0]
    deleted_books = [b for b in books if b.is_deleted == 1]

    active_loans = [l for l in loans if l.return_date is None]
    overdue_loans = [
        l for l in active_loans if _calculate_overdue_days(l.due_date, today) > 0
    ]
    collected_fines = sum(l.fine for l in loans if l.return_date is not None)
    pending_fines = sum(
        _calculate_overdue_days(l.due_date, today) * config.FINE_PER_DAY
        for l in overdue_loans
    )

    return {
        "total_titles": len(active_books),
        "total_copies": sum(b.total for b in active_books),
        "available_copies": sum(b.available for b in active_books),
        "deleted_titles": len(deleted_books),
        "active_loans": len(active_loans),
        "overdue_loans": len(overdue_loans),
        "returned_loans": len(loans) - len(active_loans),
        "collected_fines": collected_fines,
        "pending_fines": pending_fines,
        "fine_per_day": config.FINE_PER_DAY,
        "loan_days": config.LOAN_DAYS,
    }
