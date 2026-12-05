import sys

from config import ACCOUNTS_PATH
from auth import check_login
from menus.books_menu import run_books_menu
from menus.loans_menu import run_loans_menu
from menus.members_menu import run_members_menu
from menus.reports_menu import run_reports_menu
from models import AppState
from storage.accounts_file import load_accounts
from ui import ask_text


def _run_main_menu(state: AppState) -> None:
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
            run_books_menu(state)
        elif choice == "2":
            run_members_menu(state)
        elif choice == "3":
            run_loans_menu(state)
        elif choice == "4":
            run_reports_menu(state)
        else:
            print("Lựa chọn không hợp lệ.")


def run_app(accounts_path: str = ACCOUNTS_PATH) -> None:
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

        print("Đăng nhập thành công.")
        _run_main_menu(AppState(accounts=accounts))


def main() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    run_app()


if __name__ == "__main__":
    main()
