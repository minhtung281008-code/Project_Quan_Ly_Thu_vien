import sys

from auth import check_login
from config import ACCOUNTS_PATH, BOOKS_PATH, LOANS_PATH, MEMBERS_PATH
from menus.books_menu import run_books_menu
from menus.loans_menu import run_loans_menu
from menus.members_menu import run_members_menu
from menus.reports_menu import run_reports_menu
from models import AppState
from storage.accounts_file import load_accounts
from storage.books_file import load_books
from storage.loans_file import load_loans
from storage.members_file import load_members
from ui import ask_text


def _load_library_state(
    accounts,
    books_path: str = BOOKS_PATH,
    members_path: str = MEMBERS_PATH,
    loans_path: str = LOANS_PATH,
) -> tuple[AppState | None, list[str]]:
    warnings: list[str] = []
    try:
        books, book_warnings = load_books(books_path)
        members, member_warnings = load_members(members_path)
        loans, loan_warnings = load_loans(loans_path)
    except (UnicodeDecodeError, OSError) as error:
        return None, [f"Không thể đọc dữ liệu thư viện: {error}"]

    warnings.extend(book_warnings)
    warnings.extend(member_warnings)
    warnings.extend(loan_warnings)
    return AppState(books=books, members=members, loans=loans, accounts=accounts), warnings


def _run_main_menu(
    state: AppState,
    books_path: str = BOOKS_PATH,
    members_path: str = MEMBERS_PATH,
    loans_path: str = LOANS_PATH,
) -> None:
    while True:
        print()
        print("=== MENU CHÍNH ===")
        print("1. Quản lý sách")
        print("2. Quản lý bạn đọc")
        print("3. Mượn và trả sách")
        print("4. Quá hạn và thống kê")
        print("0. Đăng xuất")
        choice = ask_text("Chọn chức năng: ")

        if choice == "0":
            print("Đã đăng xuất.")
            return
        if choice == "1":
            run_books_menu(state, books_path=books_path)
        elif choice == "2":
            run_members_menu(state, members_path=members_path)
        elif choice == "3":
            run_loans_menu(state, books_path=books_path, loans_path=loans_path)
        elif choice == "4":
            run_reports_menu(state)
        else:
            print("Lựa chọn không hợp lệ.")


def run_app(
    accounts_path: str = ACCOUNTS_PATH,
    books_path: str = BOOKS_PATH,
    members_path: str = MEMBERS_PATH,
    loans_path: str = LOANS_PATH,
) -> None:
    while True:
        accounts, warnings = load_accounts(accounts_path)
        for warning in warnings:
            print(warning)
        if not accounts:
            print("Không có tài khoản hợp lệ. Hãy kiểm tra tệp tài khoản rồi thử lại.")
            return

        username = ask_text("Tên đăng nhập (0 để thoát): ")
        if username == "0":
            print("Đã thoát chương trình.")
            return

        password = input("Mật khẩu: ")
        if not check_login(accounts, username, password):
            print("Tên đăng nhập hoặc mật khẩu không đúng.")
            continue

        state, data_warnings = _load_library_state(
            accounts,
            books_path=books_path,
            members_path=members_path,
            loans_path=loans_path,
        )
        for warning in data_warnings:
            print(warning)
        if state is None:
            continue

        print("Đăng nhập thành công.")
        _run_main_menu(
            state,
            books_path=books_path,
            members_path=members_path,
            loans_path=loans_path,
        )


def main() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    run_app()


if __name__ == "__main__":
    main()
