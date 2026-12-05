import unittest

from library.models import Book, Loan, Reader
from library.services import (
    add_book,
    add_reader,
    restore_book,
    restore_reader,
    search_books,
    soft_delete_book,
    soft_delete_reader,
    sort_books,
    update_book,
    update_reader,
)


class BookServiceTests(unittest.TestCase):
    def setUp(self):
        self.books = [Book("B001", "Python căn bản", "An", "Công nghệ", 2024, 2)]

    def test_add_book_trims_required_text(self):
        book = Book(" B002 ", "  Nhà giả kim ", " Paulo ", " Tiểu thuyết ", 1988, 1)

        add_book(self.books, book)

        self.assertEqual(
            Book("B002", "Nhà giả kim", "Paulo", "Tiểu thuyết", 1988, 1),
            self.books[-1],
        )

    def test_add_book_rejects_blank_required_text(self):
        book = Book("B002", "  ", "Paulo", "Tiểu thuyết", 1988, 1)

        with self.assertRaises(ValueError):
            add_book(self.books, book)

        self.assertEqual(1, len(self.books))

    def test_add_book_rejects_duplicate_identifier_ignoring_case_and_spaces(self):
        with self.assertRaises(ValueError):
            add_book(
                self.books,
                Book(" b001 ", "Duplicate", "Writer", "Other", 2020, 1),
            )

        self.assertEqual(1, len(self.books))

    def test_add_book_rejects_invalid_year_and_quantity(self):
        invalid_books = [
            Book("B002", "Title", "Author", "Category", 0, 1),
            Book("B003", "Title", "Author", "Category", 9999, 1),
            Book("B004", "Title", "Author", "Category", 2024, 0),
        ]

        for invalid_book in invalid_books:
            with self.subTest(book_id=invalid_book.id):
                with self.assertRaises(ValueError):
                    add_book(self.books, invalid_book)

        self.assertEqual(1, len(self.books))

    def test_update_book_changes_details_without_changing_identifier(self):
        update_book(
            self.books,
            "B001",
            Book("B001", "  Python nâng cao ", " Bình ", " Công nghệ ", 2025, 4),
        )

        self.assertEqual(
            Book("B001", "Python nâng cao", "Bình", "Công nghệ", 2025, 4),
            self.books[0],
        )

    def test_update_book_rejects_missing_identifier(self):
        with self.assertRaises(LookupError):
            update_book(
                self.books,
                "B999",
                Book("B999", "Title", "Author", "Category", 2024, 1),
            )

    def test_soft_delete_keeps_book_and_restore_activates_it(self):
        soft_delete_book(self.books, "B001", [])

        self.assertEqual(1, len(self.books))
        self.assertTrue(self.books[0].is_deleted)

        restore_book(self.books, "B001")

        self.assertFalse(self.books[0].is_deleted)

    def test_cannot_soft_delete_book_with_unreturned_loan(self):
        loans = [Loan("L001", "B001", "R001", "2026-01-01", "2026-01-15")]

        with self.assertRaises(ValueError):
            soft_delete_book(self.books, "B001", loans)

        self.assertFalse(self.books[0].is_deleted)

    def test_restore_rejects_identifier_already_used_by_active_book(self):
        books = [
            Book("B001", "Active", "A", "One", 2024, 1),
            Book("B001", "Deleted", "B", "Two", 2023, 1, True),
        ]

        with self.assertRaises(ValueError):
            restore_book(books, "B001")

        self.assertTrue(books[1].is_deleted)

    def test_search_matches_title_author_and_category_only_for_active_books(self):
        books = [
            Book("B001", "Python căn bản", "An", "Công nghệ", 2024, 1),
            Book("B002", "Nhà giả kim", "Paulo Coelho", "Tiểu thuyết", 1988, 1),
            Book("B003", "Python đã xóa", "Bình", "Công nghệ", 2022, 1, True),
        ]

        self.assertEqual(["B001"], [book.id for book in search_books(books, "CÔNG NGHỆ")])
        self.assertEqual(["B002"], [book.id for book in search_books(books, "coelho")])

    def test_sort_books_supports_title_and_year_in_both_directions_and_hides_deleted(self):
        books = [
            Book("B001", "Python", "An", "Code", 2024, 1),
            Book("B002", "Algorithms", "Bình", "Code", 2020, 1),
            Book("B003", "Hidden", "C", "Code", 1999, 1, True),
        ]

        self.assertEqual(["B002", "B001"], [book.id for book in sort_books(books, "title")])
        self.assertEqual(
            ["B001", "B002"],
            [book.id for book in sort_books(books, "title", descending=True)],
        )
        self.assertEqual(["B002", "B001"], [book.id for book in sort_books(books, "year")])
        self.assertEqual(
            ["B001", "B002"],
            [book.id for book in sort_books(books, "year", descending=True)],
        )

    def test_sort_rejects_unsupported_field(self):
        with self.assertRaises(ValueError):
            sort_books(self.books, "author")


class ReaderServiceTests(unittest.TestCase):
    def setUp(self):
        self.readers = [Reader("R001", "Nguyễn An", "an@example.com")]

    def test_add_reader_trims_text_and_rejects_duplicate_id(self):
        add_reader(self.readers, Reader(" R002 ", "  Trần Bình ", " binh@example.com "))

        self.assertEqual(
            Reader("R002", "Trần Bình", "binh@example.com"),
            self.readers[-1],
        )
        with self.assertRaises(ValueError):
            add_reader(self.readers, Reader("r001", "Another", "other@example.com"))

    def test_add_reader_rejects_blank_name_and_invalid_email(self):
        invalid_readers = [
            Reader("R002", " ", "reader@example.com"),
            Reader("R003", "Reader", "not-an-email"),
        ]

        for reader in invalid_readers:
            with self.subTest(reader_id=reader.id):
                with self.assertRaises(ValueError):
                    add_reader(self.readers, reader)

        self.assertEqual(1, len(self.readers))

    def test_update_reader_changes_details(self):
        update_reader(
            self.readers,
            "R001",
            Reader("R001", "  Nguyễn Bình ", " binh@example.com "),
        )

        self.assertEqual(Reader("R001", "Nguyễn Bình", "binh@example.com"), self.readers[0])

    def test_soft_delete_keeps_reader_and_restore_activates_it(self):
        soft_delete_reader(self.readers, "R001")

        self.assertEqual(1, len(self.readers))
        self.assertTrue(self.readers[0].is_deleted)

        restore_reader(self.readers, "R001")

        self.assertFalse(self.readers[0].is_deleted)


if __name__ == "__main__":
    unittest.main()
