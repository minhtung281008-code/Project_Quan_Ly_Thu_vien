import re
from datetime import date, timedelta
from uuid import uuid4

from library.models import Book, Loan, Reader


_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
LOAN_PERIOD_DAYS = 14
LATE_FEE_PER_DAY = 5000


def _required_text(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} is required")
    return value.strip()


def _validated_book(book: Book) -> Book:
    year = book.year
    quantity = book.quantity
    if isinstance(year, bool) or not isinstance(year, int):
        raise ValueError("Publication year must be a whole number")
    if year < 1 or year > date.today().year + 1:
        raise ValueError("Publication year is out of range")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
        raise ValueError("Quantity must be a positive whole number")

    return Book(
        id=_required_text(book.id, "Book ID"),
        title=_required_text(book.title, "Title"),
        author=_required_text(book.author, "Author"),
        category=_required_text(book.category, "Category"),
        year=year,
        quantity=quantity,
    )


def _validated_reader(reader: Reader) -> Reader:
    reader_id = _required_text(reader.id, "Reader ID")
    full_name = _required_text(reader.full_name, "Reader name")
    email = _required_text(reader.email, "Email")
    if not _EMAIL_PATTERN.fullmatch(email):
        raise ValueError("Enter a valid email address")
    return Reader(id=reader_id, full_name=full_name, email=email)


def _ensure_unique_id(records: list[Book] | list[Reader], record_id: str, current=None) -> None:
    normalized_id = record_id.casefold()
    if any(record is not current and record.id.casefold() == normalized_id for record in records):
        raise ValueError("Identifier already exists")


def _find_active(records: list[Book] | list[Reader], record_id: str):
    normalized_id = record_id.strip().casefold()
    for record in records:
        if record.id.casefold() == normalized_id and not record.is_deleted:
            return record
    raise LookupError("Active record not found")


def _find_deleted(records: list[Book] | list[Reader], record_id: str):
    normalized_id = record_id.strip().casefold()
    for record in records:
        if record.id.casefold() == normalized_id and record.is_deleted:
            return record
    raise LookupError("Deleted record not found")


def add_book(books: list[Book], book: Book) -> None:
    validated = _validated_book(book)
    _ensure_unique_id(books, validated.id)
    books.append(validated)


def update_book(books: list[Book], book_id: str, updated: Book) -> None:
    current = _find_active(books, book_id)
    validated = _validated_book(updated)
    if validated.id.casefold() != current.id.casefold():
        raise ValueError("Book ID cannot be changed")
    _ensure_unique_id(books, validated.id, current=current)
    current.title = validated.title
    current.author = validated.author
    current.category = validated.category
    current.year = validated.year
    current.quantity = validated.quantity


def soft_delete_book(books: list[Book], book_id: str, loans: list[Loan]) -> None:
    book = _find_active(books, book_id)
    has_active_loan = any(
        loan.book_id.casefold() == book.id.casefold() and loan.returned_at is None
        for loan in loans
    )
    if has_active_loan:
        raise ValueError("Cannot delete a book with an active loan")
    book.is_deleted = True


def restore_book(books: list[Book], book_id: str) -> None:
    book = _find_deleted(books, book_id)
    _ensure_unique_id(books, book.id, current=book)
    book.is_deleted = False


def add_reader(readers: list[Reader], reader: Reader) -> None:
    validated = _validated_reader(reader)
    _ensure_unique_id(readers, validated.id)
    readers.append(validated)


def update_reader(readers: list[Reader], reader_id: str, updated: Reader) -> None:
    current = _find_active(readers, reader_id)
    validated = _validated_reader(updated)
    if validated.id.casefold() != current.id.casefold():
        raise ValueError("Reader ID cannot be changed")
    _ensure_unique_id(readers, validated.id, current=current)
    current.full_name = validated.full_name
    current.email = validated.email


def soft_delete_reader(readers: list[Reader], reader_id: str) -> None:
    reader = _find_active(readers, reader_id)
    reader.is_deleted = True


def restore_reader(readers: list[Reader], reader_id: str) -> None:
    reader = _find_deleted(readers, reader_id)
    _ensure_unique_id(readers, reader.id, current=reader)
    reader.is_deleted = False


def search_books(books: list[Book], query: str) -> list[Book]:
    active_books = [book for book in books if not book.is_deleted]
    normalized_query = query.strip().casefold()
    if not normalized_query:
        return active_books
    return [
        book
        for book in active_books
        if any(
            normalized_query in value.casefold()
            for value in (book.id, book.title, book.author, book.category)
        )
    ]


def sort_books(
    books: list[Book], sort_by: str, descending: bool = False
) -> list[Book]:
    if sort_by == "title":
        key = lambda book: book.title.casefold()
    elif sort_by == "year":
        key = lambda book: book.year
    else:
        raise ValueError("Unsupported sort field")

    return sorted(
        (book for book in books if not book.is_deleted),
        key=key,
        reverse=descending,
    )


def borrow_book(
    books: list[Book],
    readers: list[Reader],
    loans: list[Loan],
    book_id: str,
    reader_id: str,
    today: date | None = None,
) -> Loan:
    book = _find_borrowable(books, book_id, "Book")
    reader = _find_borrowable(readers, reader_id, "Reader")
    active_loans = sum(
        loan.book_id.casefold() == book.id.casefold() and loan.returned_at is None
        for loan in loans
    )
    if active_loans >= book.quantity:
        raise ValueError("No available copies of this book")

    borrow_date = today or date.today()
    loan_ids = {loan.id.casefold() for loan in loans}
    loan_id = f"L{uuid4().hex[:8].upper()}"
    while loan_id.casefold() in loan_ids:
        loan_id = f"L{uuid4().hex[:8].upper()}"

    loan = Loan(
        id=loan_id,
        book_id=book.id,
        reader_id=reader.id,
        borrowed_at=borrow_date.isoformat(),
        due_at=(borrow_date + timedelta(days=LOAN_PERIOD_DAYS)).isoformat(),
    )
    loans.append(loan)
    return loan


def _find_borrowable(records: list[Book] | list[Reader], record_id: str, label: str):
    normalized_id = record_id.strip().casefold()
    record = next(
        (item for item in records if item.id.casefold() == normalized_id),
        None,
    )
    if record is None:
        raise LookupError(f"{label} not found")
    if record.is_deleted:
        raise ValueError(f"{label} has been deleted")
    return record


def return_book(
    loans: list[Loan], loan_id: str, today: date | None = None
) -> Loan:
    normalized_id = loan_id.strip().casefold()
    loan = next(
        (item for item in loans if item.id.casefold() == normalized_id),
        None,
    )
    if loan is None:
        raise LookupError("Loan not found")
    if loan.returned_at is not None:
        raise ValueError("Loan has already been returned")
    loan.returned_at = (today or date.today()).isoformat()
    return loan


def late_days(loan: Loan, as_of: date | None = None) -> int:
    due_date = date.fromisoformat(loan.due_at)
    end_date = (
        date.fromisoformat(loan.returned_at)
        if loan.returned_at is not None
        else as_of or date.today()
    )
    return max(0, (end_date - due_date).days)


def late_fee(loan: Loan, as_of: date | None = None) -> int:
    return late_days(loan, as_of) * LATE_FEE_PER_DAY


def is_overdue(loan: Loan, as_of: date | None = None) -> bool:
    return loan.returned_at is None and late_days(loan, as_of) > 0
