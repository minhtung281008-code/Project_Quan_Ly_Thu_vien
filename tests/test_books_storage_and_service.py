import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from models import AppState, Book, Loan
from services.books_service import (
    add_book,
    restore_book,
    search_books,
    soft_delete_book,
    sort_books,
    update_book,
)
from storage.books_file import load_books, save_books


class BooksTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.books_path = str(Path(self.temp_dir.name) / "books.txt")
        self.state = AppState()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_and_load_books_round_trip_with_warnings_for_bad_rows(self):
        book = Book("B001", "Lập trình Python", "Nguyễn Văn A", "CNTT", 2024, 5, 4, 0)
        save_books([book], self.books_path)

        content = Path(self.books_path).read_text(encoding="utf-8")
        content += "B002|Thiếu trường\n"
        content += "B003|Sách lỗi|Tác giả|CNTT|abc|3|3|0\n"
        content += "B001|Trùng mã|Tác giả|CNTT|2023|2|2|0\n"
        Path(self.books_path).write_text(content, encoding="utf-8")

        loaded, warnings = load_books(self.books_path)
        self.assertEqual(loaded, [book])
        self.assertEqual(len(warnings), 3)
        self.assertIn("Dòng 2", warnings[0])
        self.assertIn("Dòng 3", warnings[1])
        self.assertIn("Dòng 4", warnings[2])

    def test_add_update_soft_delete_and_restore_book(self):
        book = add_book(
            self.state,
            "B001",
            "Cấu trúc dữ liệu",
            "Trần B",
            "CNTT",
            2022,
            3,
            books_path=self.books_path,
        )
        self.assertEqual(book.available, 3)

        with self.assertRaises(ValueError):
            add_book(
                self.state,
                "B001",
                "Sách trùng",
                "Ai đó",
                "CNTT",
                2022,
                1,
                books_path=self.books_path,
            )

        updated = update_book(
            self.state,
            "B001",
            title="Cấu trúc dữ liệu & Giải thuật",
            total=5,
            books_path=self.books_path,
        )
        self.assertEqual(updated.title, "Cấu trúc dữ liệu & Giải thuật")
        self.assertEqual(updated.available, 5)

        soft_delete_book(self.state, "B001", books_path=self.books_path)
        self.assertEqual(book.is_deleted, 1)

        # ID of soft-deleted book cannot be reused
        with self.assertRaises(ValueError):
            add_book(
                self.state,
                "B001",
                "Trùng mã đã xóa",
                "Tác giả",
                "CNTT",
                2023,
                2,
                books_path=self.books_path,
            )

        restore_book(self.state, "B001", books_path=self.books_path)
        self.assertEqual(book.is_deleted, 0)

        loaded, warnings = load_books(self.books_path)
        self.assertEqual(warnings, [])
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0].title, "Cấu trúc dữ liệu & Giải thuật")

    def test_cannot_soft_delete_book_with_active_loan_or_shrink_below_borrowed(self):
        book = add_book(
            self.state,
            "B001",
            "Python Cơ Bản",
            "Lê C",
            "CNTT",
            2021,
            2,
            books_path=self.books_path,
        )
        book.available = 1
        today = date(2026, 12, 1)
        self.state.loans.append(
            Loan("L001", "B001", "M001", today, today + timedelta(days=14), None)
        )

        with self.assertRaises(ValueError):
            soft_delete_book(self.state, "B001", books_path=self.books_path)

        with self.assertRaises(ValueError):
            update_book(self.state, "B001", total=0, books_path=self.books_path)

    def test_search_and_sort_books(self):
        add_book(self.state, "B002", "Giải tích", "Nguyễn A", "Toán", 2020, 2, self.books_path)
        add_book(self.state, "B001", "Đại số", "Trần B", "Toán", 2023, 4, self.books_path)

        found = search_books(self.state, "toán")
        self.assertEqual(len(found), 2)
        self.assertEqual([b.book_id for b in sort_books(found, "year")], ["B002", "B001"])
        self.assertEqual([b.book_id for b in sort_books(found, "book_id")], ["B001", "B002"])


if __name__ == "__main__":
    unittest.main()
