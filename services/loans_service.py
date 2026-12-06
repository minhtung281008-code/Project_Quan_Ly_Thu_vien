from datetime import date, timedelta

from config import BOOKS_PATH, FINE_PER_DAY, LOAN_DAYS, LOANS_PATH, MAX_ACTIVE_LOANS
from models import AppState, Loan
from services.books_service import find_book
from services.members_service import find_member
from services.validators import validate_text_field
from storage.books_file import save_books
from storage.loans_file import save_loans


def find_loan(state: AppState, loan_id: str) -> Loan | None:
    target = loan_id.strip()
    for loan in state.loans:
        if loan.loan_id == target:
            return loan
    return None


def get_active_loans_for_member(state: AppState, member_id: str) -> list[Loan]:
    target = member_id.strip()
    return [
        loan
        for loan in state.loans
        if loan.member_id == target and loan.return_date is None
    ]


def calculate_overdue_days(loan: Loan, as_of: date | None = None) -> int:
    effective_date = loan.return_date if loan.return_date is not None else (as_of or date.today())
    return max(0, (effective_date - loan.due_date).days)


def calculate_fine(loan: Loan, as_of: date | None = None) -> int:
    return calculate_overdue_days(loan, as_of) * FINE_PER_DAY


def generate_loan_id(state: AppState) -> str:
    existing = {loan.loan_id for loan in state.loans}
    index = len(state.loans) + 1
    while f"L{index:03d}" in existing:
        index += 1
    return f"L{index:03d}"


def _persist_books_and_loans(
    state: AppState,
    books_path: str,
    loans_path: str,
    rollback_memory,
) -> None:
    books_saved = False
    try:
        save_books(state.books, books_path)
        books_saved = True
        save_loans(state.loans, loans_path)
    except Exception:
        rollback_memory()
        if books_saved:
            save_books(state.books, books_path)
        raise


def borrow_book(
    state: AppState,
    book_id: str,
    member_id: str,
    borrow_date: date | None = None,
    loan_id: str | None = None,
    books_path: str = BOOKS_PATH,
    loans_path: str = LOANS_PATH,
) -> Loan:
    cleaned_book_id = validate_text_field(book_id, "Mã sách")
    cleaned_member_id = validate_text_field(member_id, "Mã bạn đọc")

    book = find_book(state, cleaned_book_id, include_deleted=False)
    if book is None:
        raise ValueError(f"Không tìm thấy sách đang hoạt động với mã '{cleaned_book_id}'.")
    if book.available <= 0:
        raise ValueError(f"Sách '{book.title}' hiện đã hết bản có sẵn để mượn.")

    member = find_member(state, cleaned_member_id, include_deleted=False)
    if member is None:
        raise ValueError(f"Không tìm thấy bạn đọc đang hoạt động với mã '{cleaned_member_id}'.")

    active_loans = get_active_loans_for_member(state, cleaned_member_id)
    if len(active_loans) >= MAX_ACTIVE_LOANS:
        raise ValueError(
            f"Bạn đọc '{member.name}' đã đạt giới hạn tối đa {MAX_ACTIVE_LOANS} lượt mượn đang mở."
        )

    resolved_loan_id = (
        validate_text_field(loan_id, "Mã phiếu mượn")
        if loan_id is not None
        else generate_loan_id(state)
    )
    if find_loan(state, resolved_loan_id) is not None:
        raise ValueError(f"Mã phiếu mượn '{resolved_loan_id}' đã tồn tại.")

    effective_borrow_date = borrow_date or date.today()
    due_date = effective_borrow_date + timedelta(days=LOAN_DAYS)
    new_loan = Loan(
        loan_id=resolved_loan_id,
        book_id=book.book_id,
        member_id=member.member_id,
        borrow_date=effective_borrow_date,
        due_date=due_date,
        return_date=None,
    )

    old_available = book.available
    book.available -= 1
    state.loans.append(new_loan)

    def rollback() -> None:
        book.available = old_available
        state.loans.pop()

    _persist_books_and_loans(state, books_path, loans_path, rollback)
    return new_loan


def return_book(
    state: AppState,
    loan_id: str,
    return_date: date | None = None,
    books_path: str = BOOKS_PATH,
    loans_path: str = LOANS_PATH,
) -> tuple[Loan, int]:
    cleaned_loan_id = validate_text_field(loan_id, "Mã phiếu mượn")
    loan = find_loan(state, cleaned_loan_id)
    if loan is None:
        raise ValueError(f"Không tìm thấy phiếu mượn với mã '{cleaned_loan_id}'.")
    if loan.return_date is not None:
        raise ValueError("Phiếu mượn này đã được trả trước đó.")

    effective_return_date = return_date or date.today()
    if effective_return_date < loan.borrow_date:
        raise ValueError("Ngày trả không được nhỏ hơn ngày mượn.")

    book = find_book(state, loan.book_id, include_deleted=True)
    if book is None:
        raise ValueError(f"Không tìm thấy thông tin sách '{loan.book_id}' của phiếu mượn.")

    old_available = book.available
    book.available = min(book.total, book.available + 1)
    loan.return_date = effective_return_date

    def rollback() -> None:
        book.available = old_available
        loan.return_date = None

    _persist_books_and_loans(state, books_path, loans_path, rollback)
    return loan, calculate_fine(loan, effective_return_date)


def search_loans(
    state: AppState,
    keyword: str = "",
    status: str = "all",
    as_of: date | None = None,
) -> list[Loan]:
    term = keyword.strip().casefold()
    today = as_of or date.today()
    results = []
    for loan in state.loans:
        is_returned = loan.return_date is not None
        is_overdue = not is_returned and today > loan.due_date

        if status == "active" and is_returned:
            continue
        if status == "overdue" and not is_overdue:
            continue
        if status == "returned" and not is_returned:
            continue

        if not term or (
            term in loan.loan_id.casefold()
            or term in loan.book_id.casefold()
            or term in loan.member_id.casefold()
        ):
            results.append(loan)
    return results
