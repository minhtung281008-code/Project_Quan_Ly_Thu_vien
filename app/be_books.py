"""[BE - Tùng] Nghiệp vụ CRUD Sách (Thêm, Xem, Sửa)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from app import config
from app.be_book_storage import load_books, save_books
from app.models import BookCreate, BookRecord, BookUpdate


def get_book_by_id(
    book_id: str, books_path: Optional[Path] = None
) -> Optional[BookRecord]:
    target = book_id.strip().upper()
    for book in load_books(books_path or config.BOOKS_PATH):
        if book.book_id == target:
            return book
    return None


def create_book(
    payload: BookCreate, books_path: Optional[Path] = None
) -> BookRecord:
    """Thêm sách mới; từ chối nếu mã sách đã tồn tại (kể cả đã xóa mềm)."""
    path = books_path or config.BOOKS_PATH
    books = load_books(path)
    if any(b.book_id == payload.book_id for b in books):
        raise ValueError(f"Mã sách '{payload.book_id}' đã tồn tại.")

    new_book = BookRecord(
        book_id=payload.book_id,
        title=payload.title,
        author=payload.author,
        category=payload.category,
        year=payload.year,
        total=payload.total,
        available=payload.total,
        is_deleted=0,
    )
    books.append(new_book)
    save_books(books, path)
    return new_book


def update_book(
    book_id: str, payload: BookUpdate, books_path: Optional[Path] = None
) -> BookRecord:
    """Cập nhật thông tin sách đang hoạt động và điều chỉnh số lượng khả dụng."""
    path = books_path or config.BOOKS_PATH
    target = book_id.strip().upper()
    books = load_books(path)
    for idx, book in enumerate(books):
        if book.book_id == target:
            if book.is_deleted == 1:
                raise ValueError("Không thể sửa sách đang nằm trong thùng rác.")
            borrowed_count = book.total - book.available
            if payload.total < borrowed_count:
                raise ValueError(
                    f"Tổng số lượng ({payload.total}) không thể nhỏ hơn số sách đang được mượn ({borrowed_count})."
                )
            updated = BookRecord(
                book_id=book.book_id,
                title=payload.title,
                author=payload.author,
                category=payload.category,
                year=payload.year,
                total=payload.total,
                available=payload.total - borrowed_count,
                is_deleted=book.is_deleted,
            )
            books[idx] = updated
            save_books(books, path)
            return updated
    raise LookupError(f"Không tìm thấy sách có mã '{target}'.")
