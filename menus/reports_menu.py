from models import AppState
from services.reports_service import (
    get_library_summary,
    get_overdue_loans,
    get_top_borrowed_books,
)
from ui import ask_text, print_table


def run_reports_menu(state: AppState) -> None:
    while True:
        print()
        print("=== QUÁ HẠN VÀ THỐNG KÊ ===")
        print("1. Danh sách phiếu mượn quá hạn")
        print("2. Thống kê tổng quan thư viện")
        print("3. Sách được mượn nhiều nhất")
        print("0. Quay lại menu chính")
        choice = ask_text("Chọn chức năng: ")

        if choice == "0":
            return
        if choice == "1":
            overdue = get_overdue_loans(state)
            headers = ["Mã phiếu", "Mã sách", "Mã bạn đọc", "Hạn trả", "Số ngày trễ", "Phí dự kiến (VNĐ)"]
            rows = [
                [
                    loan.loan_id,
                    loan.book_id,
                    loan.member_id,
                    loan.due_date.isoformat(),
                    str(days),
                    f"{fine:,}",
                ]
                for loan, days, fine in overdue
            ]
            print_table(headers, rows)
        elif choice == "2":
            summary = get_library_summary(state)
            headers = ["Chỉ số", "Giá trị"]
            rows = [
                ["Đầu sách đang hoạt động", str(summary["active_books"])],
                ["Đầu sách đã xóa mềm", str(summary["deleted_books"])],
                ["Tổng số bản sách", str(summary["total_copies"])],
                ["Số bản còn sẵn", str(summary["available_copies"])],
                ["Số bản đang được mượn", str(summary["borrowed_copies"])],
                ["Bạn đọc đang hoạt động", str(summary["active_members"])],
                ["Bạn đọc đã xóa mềm", str(summary["deleted_members"])],
                ["Tổng số phiếu mượn", str(summary["total_loans"])],
                ["Phiếu đang mượn", str(summary["active_loans"])],
                ["Phiếu đang quá hạn", str(summary["overdue_loans"])],
                ["Phiếu đã trả", str(summary["returned_loans"])],
                ["Phí quá hạn chưa thu (VNĐ)", f"{summary['total_unpaid_fines']:,}"],
                ["Phí quá hạn đã thu (VNĐ)", f"{summary['total_returned_fines']:,}"],
            ]
            print_table(headers, rows)
        elif choice == "3":
            top_books = get_top_borrowed_books(state)
            headers = ["Mã sách", "Tên sách", "Số lượt mượn"]
            rows = [[book_id, title, str(count)] for book_id, title, count in top_books]
            print_table(headers, rows)
        else:
            print("Lựa chọn không hợp lệ.")
