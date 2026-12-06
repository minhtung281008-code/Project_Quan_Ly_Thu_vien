from config import BOOKS_PATH
from models import AppState, Book
from services.validators import validate_text_field
from storage.books_file import save_books


def find_book(state: AppState, book_id: str, include_deleted: bool = False) -> Book | None:
    target = book_id.strip()
    for book in state.books:
        if book.book_id == target and (include_deleted or book.is_deleted == 0):
            return book
    return None


def add_book(
    state: AppState,
    book_id: str,
    title: str,
    author: str,
    category: str,
    year: int,
    total: int,
    books_path: str = BOOKS_PATH,
) -> Book:
    cleaned_id = validate_text_field(book_id, "Mã sách")
    cleaned_title = validate_text_field(title, "Tên sách")
    cleaned_author = validate_text_field(author, "Tác giả")
    cleaned_category = validate_text_field(category, "Thể loại")

    if find_book(state, cleaned_id, include_deleted=True) is not None:
        raise ValueError(f"Mã sách '{cleaned_id}' đã tồn tại (bao gồm cả sách đã xóa mềm).")
    if year < 1 or year > 9999:
        raise ValueError("Năm xuất bản phải nằm trong khoảng 1 đến 9999.")
    if total < 1:
        raise ValueError("Tổng số lượng sách phải lớn hơn hoặc bằng 1.")

    book = Book(
        book_id=cleaned_id,
        title=cleaned_title,
        author=cleaned_author,
        category=cleaned_category,
        year=year,
        total=total,
        available=total,
        is_deleted=0,
    )
    state.books.append(book)
    try:
        save_books(state.books, books_path)
    except Exception:
        state.books.pop()
        raise
    return book


def update_book(
    state: AppState,
    book_id: str,
    title: str | None = None,
    author: str | None = None,
    category: str | None = None,
    year: int | None = None,
    total: int | None = None,
    books_path: str = BOOKS_PATH,
) -> Book:
    book = find_book(state, book_id, include_deleted=False)
    if book is None:
        raise ValueError(f"Không tìm thấy sách đang hoạt động với mã '{book_id.strip()}'.")

    old_values = (
        book.title,
        book.author,
        book.category,
        book.year,
        book.total,
        book.available,
    )

    new_title = validate_text_field(title, "Tên sách") if title is not None else book.title
    new_author = validate_text_field(author, "Tác giả") if author is not None else book.author
    new_category = validate_text_field(category, "Thể loại") if category is not None else book.category
    new_year = year if year is not None else book.year
    if new_year < 1 or new_year > 9999:
        raise ValueError("Năm xuất bản phải nằm trong khoảng 1 đến 9999.")

    new_total = total if total is not None else book.total
    borrowed = book.total - book.available
    if new_total < borrowed:
        raise ValueError(
            f"Tổng số lượng mới ({new_total}) không thể nhỏ hơn số sách đang được mượn ({borrowed})."
        )
    new_available = new_total - borrowed

    book.title = new_title
    book.author = new_author
    book.category = new_category
    book.year = new_year
    book.total = new_total
    book.available = new_available

    try:
        save_books(state.books, books_path)
    except Exception:
        book.title, book.author, book.category, book.year, book.total, book.available = old_values
        raise
    return book


def soft_delete_book(
    state: AppState,
    book_id: str,
    books_path: str = BOOKS_PATH,
) -> Book:
    book = find_book(state, book_id, include_deleted=False)
    if book is None:
        raise ValueError(f"Không tìm thấy sách đang hoạt động với mã '{book_id.strip()}'.")

    has_active_loan = any(
        loan.book_id == book.book_id and loan.return_date is None
        for loan in state.loans
    )
    if has_active_loan:
        raise ValueError("Không thể xóa sách đang có phiếu mượn chưa trả.")

    book.is_deleted = 1
    try:
        save_books(state.books, books_path)
    except Exception:
        book.is_deleted = 0
        raise
    return book


def restore_book(
    state: AppState,
    book_id: str,
    books_path: str = BOOKS_PATH,
) -> Book:
    book = find_book(state, book_id, include_deleted=True)
    if book is None:
        raise ValueError(f"Không tìm thấy sách với mã '{book_id.strip()}'.")
    if book.is_deleted == 0:
        raise ValueError("Sách này đang hoạt động, không cần khôi phục.")

    book.is_deleted = 0
    try:
        save_books(state.books, books_path)
    except Exception:
        book.is_deleted = 1
        raise
    return book


def search_books(
    state: AppState,
    keyword: str,
    include_deleted: bool = False,
) -> list[Book]:
    term = keyword.strip().casefold()
    results = []
    for book in state.books:
        if not include_deleted and book.is_deleted != 0:
            continue
        if not term or (
            term in book.book_id.casefold()
            or term in book.title.casefold()
            or term in book.author.casefold()
            or term in book.category.casefold()
        ):
            results.append(book)
    return results


def sort_books(books: list[Book], sort_by: str = "book_id") -> list[Book]:
    key_map = {
        "book_id": lambda b: b.book_id.casefold(),
        "title": lambda b: b.title.casefold(),
        "author": lambda b: b.author.casefold(),
        "year": lambda b: b.year,
        "available": lambda b: b.available,
    }
    if sort_by not in key_map:
        raise ValueError("Tiêu chí sắp xếp không hợp lệ.")
    return sorted(books, key=key_map[sort_by])
