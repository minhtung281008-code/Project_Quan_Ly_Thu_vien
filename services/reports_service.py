from collections import Counter
from datetime import date

from models import AppState, Loan
from services.books_service import find_book
from services.loans_service import calculate_fine, calculate_overdue_days


def get_overdue_loans(
    state: AppState,
    as_of: date | None = None,
) -> list[tuple[Loan, int, int]]:
    today = as_of or date.today()
    overdue: list[tuple[Loan, int, int]] = []
    for loan in state.loans:
        if loan.return_date is None and today > loan.due_date:
            days = calculate_overdue_days(loan, today)
            fine = calculate_fine(loan, today)
            overdue.append((loan, days, fine))
    overdue.sort(key=lambda item: item[1], reverse=True)
    return overdue


def get_library_summary(state: AppState, as_of: date | None = None) -> dict[str, int]:
    today = as_of or date.today()
    active_books = [book for book in state.books if book.is_deleted == 0]
    deleted_books = [book for book in state.books if book.is_deleted == 1]
    active_members = [member for member in state.members if member.is_deleted == 0]
    deleted_members = [member for member in state.members if member.is_deleted == 1]

    total_copies = sum(book.total for book in active_books)
    available_copies = sum(book.available for book in active_books)
    borrowed_copies = total_copies - available_copies

    active_loans = [loan for loan in state.loans if loan.return_date is None]
    returned_loans = [loan for loan in state.loans if loan.return_date is not None]
    overdue_loans = [loan for loan in active_loans if today > loan.due_date]

    total_unpaid_fines = sum(calculate_fine(loan, today) for loan in overdue_loans)
    total_returned_fines = sum(calculate_fine(loan) for loan in returned_loans)

    return {
        "active_books": len(active_books),
        "deleted_books": len(deleted_books),
        "total_copies": total_copies,
        "available_copies": available_copies,
        "borrowed_copies": borrowed_copies,
        "active_members": len(active_members),
        "deleted_members": len(deleted_members),
        "total_loans": len(state.loans),
        "active_loans": len(active_loans),
        "overdue_loans": len(overdue_loans),
        "returned_loans": len(returned_loans),
        "total_unpaid_fines": total_unpaid_fines,
        "total_returned_fines": total_returned_fines,
    }


def get_top_borrowed_books(
    state: AppState,
    limit: int = 5,
) -> list[tuple[str, str, int]]:
    counts = Counter(loan.book_id for loan in state.loans)
    results: list[tuple[str, str, int]] = []
    for book_id, count in counts.most_common(limit):
        book = find_book(state, book_id, include_deleted=True)
        title = book.title if book is not None else "(Không rõ tên sách)"
        results.append((book_id, title, count))
    return results
