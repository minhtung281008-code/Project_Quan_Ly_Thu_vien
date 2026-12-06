from datetime import date

from config import BOOKS_PATH, LOANS_PATH
from models import AppState, Loan
from services.loans_service import (
    borrow_book,
    calculate_fine,
    return_book,
    search_loans,
)
from ui import ask_text, print_table


def _loan_status_label(loan: Loan, today: date) -> str:
    if loan.return_date is not None:
        return "Đã trả"
    if today > loan.due_date:
        return "Quá hạn"
    return "Đang mượn"


def _print_loans(loans: list[Loan]) -> None:
    today = date.today()
    headers = ["Mã phiếu", "Mã sách", "Mã bạn đọc", "Ngày mượn", "Hạn trả", "Ngày trả", "Trạng thái", "Phí (VNĐ)"]
    rows = [
        [
            loan.loan_id,
            loan.book_id,
            loan.member_id,
            loan.borrow_date.isoformat(),
            loan.due_date.isoformat(),
            loan.return_date.isoformat() if loan.return_date else "-",
            _loan_status_label(loan, today),
            f"{calculate_fine(loan, today):,}",
        ]
        for loan in loans
    ]
    print_table(headers, rows)


def run_loans_menu(
    state: AppState,
    books_path: str = BOOKS_PATH,
    loans_path: str = LOANS_PATH,
) -> None:
    while True:
        print()
        print("=== MƯỢN VÀ TRẢ SÁCH ===")
        print("1. Lập phiếu mượn sách")
        print("2. Trả sách")
        print("3. Xem và tìm kiếm lịch sử mượn/trả")
        print("0. Quay lại menu chính")
        choice = ask_text("Chọn chức năng: ")

        if choice == "0":
            return
        if choice == "1":
            book_id = ask_text("Mã sách muốn mượn: ")
            member_id = ask_text("Mã bạn đọc: ")
            try:
                loan = borrow_book(
                    state,
                    book_id,
                    member_id,
                    books_path=books_path,
                    loans_path=loans_path,
                )
                print(
                    f"Tạo phiếu mượn '{loan.loan_id}' thành công. "
                    f"Hạn trả: {loan.due_date.isoformat()}."
                )
            except (ValueError, OSError) as error:
                print(f"Lỗi: {error}")
        elif choice == "2":
            loan_id = ask_text("Nhập mã phiếu mượn cần trả: ")
            try:
                loan, fine = return_book(
                    state,
                    loan_id,
                    books_path=books_path,
                    loans_path=loans_path,
                )
                print(f"Đã trả sách cho phiếu '{loan.loan_id}'. Phí quá hạn: {fine:,} VNĐ.")
            except (ValueError, OSError) as error:
                print(f"Lỗi: {error}")
        elif choice == "3":
            keyword = ask_text("Từ khóa (mã phiếu/sách/bạn đọc, Enter để xem tất cả): ", allow_empty=True)
            print("Lọc trạng thái: 1. Tất cả  2. Đang mượn  3. Quá hạn  4. Đã trả")
            filter_choice = ask_text("Chọn trạng thái [1]: ", allow_empty=True) or "1"
            status_map = {
                "1": "all",
                "2": "active",
                "3": "overdue",
                "4": "returned",
            }
            status = status_map.get(filter_choice)
            if status is None:
                print("Lựa chọn trạng thái không hợp lệ.")
                continue
            _print_loans(search_loans(state, keyword=keyword, status=status))
        else:
            print("Lựa chọn không hợp lệ.")
