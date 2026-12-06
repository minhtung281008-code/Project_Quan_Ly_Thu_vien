from config import BOOKS_PATH
from models import AppState, Book
from services.books_service import (
    add_book,
    find_book,
    restore_book,
    search_books,
    soft_delete_book,
    sort_books,
    update_book,
)
from ui import ask_int, ask_text, confirm, print_table


def _print_books(books: list[Book]) -> None:
    headers = ["Mã sách", "Tên sách", "Tác giả", "Thể loại", "Năm", "Tổng", "Còn lại", "Trạng thái"]
    rows = [
        [
            book.book_id,
            book.title,
            book.author,
            book.category,
            str(book.year),
            str(book.total),
            str(book.available),
            "Đã xóa" if book.is_deleted else "Hoạt động",
        ]
        for book in books
    ]
    print_table(headers, rows)


def run_books_menu(state: AppState, books_path: str = BOOKS_PATH) -> None:
    while True:
        print()
        print("=== QUẢN LÝ SÁCH ===")
        print("1. Xem danh sách sách")
        print("2. Thêm sách mới")
        print("3. Cập nhật thông tin sách")
        print("4. Tìm kiếm và sắp xếp sách")
        print("5. Xóa mềm sách")
        print("6. Khôi phục sách đã xóa")
        print("0. Quay lại menu chính")
        choice = ask_text("Chọn chức năng: ")

        if choice == "0":
            return
        if choice == "1":
            include_deleted = confirm("Hiển thị cả sách đã xóa mềm? (c/k): ")
            books = [b for b in state.books if include_deleted or b.is_deleted == 0]
            _print_books(books)
        elif choice == "2":
            book_id = ask_text("Mã sách: ")
            title = ask_text("Tên sách: ")
            author = ask_text("Tác giả: ")
            category = ask_text("Thể loại: ")
            year = ask_int("Năm xuất bản: ", 1, 9999)
            total = ask_int("Tổng số lượng: ", 1, 100000)
            try:
                book = add_book(state, book_id, title, author, category, year, total, books_path)
                print(f"Đã thêm sách '{book.title}' ({book.book_id}).")
            except (ValueError, OSError) as error:
                print(f"Lỗi: {error}")
        elif choice == "3":
            book_id = ask_text("Nhập mã sách cần sửa: ")
            existing = find_book(state, book_id, include_deleted=False)
            if existing is None:
                print("Không tìm thấy sách đang hoạt động với mã này.")
                continue
            print("Nhấn Enter để giữ nguyên giá trị hiện tại.")
            title = ask_text(f"Tên sách [{existing.title}]: ", allow_empty=True)
            author = ask_text(f"Tác giả [{existing.author}]: ", allow_empty=True)
            category = ask_text(f"Thể loại [{existing.category}]: ", allow_empty=True)
            year_text = ask_text(f"Năm xuất bản [{existing.year}]: ", allow_empty=True)
            total_text = ask_text(f"Tổng số lượng [{existing.total}]: ", allow_empty=True)
            try:
                year = int(year_text) if year_text else None
                total = int(total_text) if total_text else None
                updated = update_book(
                    state,
                    book_id,
                    title=title or None,
                    author=author or None,
                    category=category or None,
                    year=year,
                    total=total,
                    books_path=books_path,
                )
                print(f"Đã cập nhật sách '{updated.title}' ({updated.book_id}).")
            except (ValueError, OSError) as error:
                print(f"Lỗi: {error}")
        elif choice == "4":
            keyword = ask_text("Từ khóa tìm kiếm (Enter để xem tất cả): ", allow_empty=True)
            print("Sắp xếp theo: 1. Mã sách  2. Tên sách  3. Tác giả  4. Năm  5. Còn lại")
            sort_choice = ask_text("Chọn kiểu sắp xếp [1]: ", allow_empty=True) or "1"
            sort_map = {
                "1": "book_id",
                "2": "title",
                "3": "author",
                "4": "year",
                "5": "available",
            }
            sort_by = sort_map.get(sort_choice)
            if sort_by is None:
                print("Lựa chọn sắp xếp không hợp lệ.")
                continue
            results = sort_books(search_books(state, keyword), sort_by=sort_by)
            _print_books(results)
        elif choice == "5":
            book_id = ask_text("Nhập mã sách cần xóa mềm: ")
            if not confirm(f"Bạn có chắc muốn xóa mềm sách '{book_id}'? (c/k): "):
                print("Đã hủy thao tác.")
                continue
            try:
                book = soft_delete_book(state, book_id, books_path)
                print(f"Đã xóa mềm sách '{book.title}' ({book.book_id}).")
            except (ValueError, OSError) as error:
                print(f"Lỗi: {error}")
        elif choice == "6":
            book_id = ask_text("Nhập mã sách cần khôi phục: ")
            try:
                book = restore_book(state, book_id, books_path)
                print(f"Đã khôi phục sách '{book.title}' ({book.book_id}).")
            except (ValueError, OSError) as error:
                print(f"Lỗi: {error}")
        else:
            print("Lựa chọn không hợp lệ.")
