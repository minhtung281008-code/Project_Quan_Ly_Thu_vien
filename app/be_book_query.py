"""[BE - Minh] Xóa mềm, thùng rác, khôi phục, tìm kiếm & sắp xếp sách."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from app import config
from app.be_book_storage import load_books, save_books
from app.be_loan_storage import load_loans
from app.models import BookRecord


def list_active_books(books_path: Optional[Path] = None) -> List[BookRecord]:
    return [b for b in load_books(books_path or config.BOOKS_PATH) if b.is_deleted == 0]


def list_deleted_books(books_path: Optional[Path] = None) -> List[BookRecord]:
    return [b for b in load_books(books_path or config.BOOKS_PATH) if b.is_deleted == 1]


def soft_delete_book(
    book_id: str,
    books_path: Optional[Path] = None,
    loans_path: Optional[Path] = None,
) -> BookRecord:
    """Chuyển sách vào thùng rác; từ chối nếu đang có phiếu mượn chưa trả."""
    b_path = books_path or config.BOOKS_PATH
    l_path = loans_path or config.LOANS_PATH
    target = book_id.strip().upper()
    loans = load_loans(l_path)
    if any(l.book_id == target and l.return_date is None for l in loans):
        raise ValueError(
            f"Không thể xóa mềm sách '{target}' vì đang có phiếu mượn chưa trả."
        )

    books = load_books(b_path)
    for idx, book in enumerate(books):
        if book.book_id == target:
            if book.is_deleted == 1:
                raise ValueError(f"Sách '{target}' đã ở trong thùng rác.")
            updated = book.model_copy(update={"is_deleted": 1})
            books[idx] = updated
            save_books(books, b_path)
            return updated
    raise LookupError(f"Không tìm thấy sách có mã '{target}'.")


def restore_book(book_id: str, books_path: Optional[Path] = None) -> BookRecord:
    """Khôi phục sách từ thùng rác về trạng thái hoạt động."""
    b_path = books_path or config.BOOKS_PATH
    target = book_id.strip().upper()
    books = load_books(b_path)
    for idx, book in enumerate(books):
        if book.book_id == target:
            if book.is_deleted == 0:
                raise ValueError(f"Sách '{target}' đang hoạt động, không cần khôi phục.")
            updated = book.model_copy(update={"is_deleted": 0})
            books[idx] = updated
            save_books(books, b_path)
            return updated
    raise LookupError(f"Không tìm thấy sách có mã '{target}' trong thùng rác.")


def search_and_sort_books(
    q: str = "",
    sort_by: str = "title",
    order: str = "asc",
    deleted: bool = False,
    books_path: Optional[Path] = None,
) -> List[BookRecord]:
    """Tìm kiếm theo mã/tên/tác giả/thể loại và sắp xếp theo tiêu chí."""
    target_flag = 1 if deleted else 0
    filtered = [
        b for b in load_books(books_path or config.BOOKS_PATH) if b.is_deleted == target_flag
    ]

    keyword = q.strip().lower()
    if keyword:
        filtered = [
            b
            for b in filtered
            if keyword in b.book_id.lower()
            or keyword in b.title.lower()
            or keyword in b.author.lower()
            or keyword in b.category.lower()
        ]

    reverse = order.strip().lower() == "desc"
    key_name = sort_by.strip().lower()
    if key_name == "year":
        filtered.sort(key=lambda b: (b.year, b.title.lower()), reverse=reverse)
    elif key_name == "available":
        filtered.sort(key=lambda b: (b.available, b.title.lower()), reverse=reverse)
    elif key_name == "book_id":
        filtered.sort(key=lambda b: b.book_id.lower(), reverse=reverse)
    else:
        filtered.sort(key=lambda b: b.title.lower(), reverse=reverse)

    return filtered
