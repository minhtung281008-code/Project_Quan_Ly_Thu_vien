import re
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from library import web
from library.models import Book, Loan, Reader
from library.storage import load_data, save_data


class WebWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.data_dir = Path(self.temporary_directory.name)
        self.app = web.create_app(self.data_dir)
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

    def login(self):
        return self.client.post(
            "/login",
            data={"username": "admin", "password": "library123"},
        )

    def test_login_accepts_demo_credentials_and_rejects_wrong_password(self):
        page = self.client.get("/login")
        self.assertEqual(200, page.status_code)

        rejected = self.client.post(
            "/login",
            data={"username": "admin", "password": "wrong"},
        )
        self.assertEqual(200, rejected.status_code)

        accepted = self.login()
        self.assertEqual(302, accepted.status_code)
        self.assertEqual("/", accepted.headers["Location"])

    def test_authenticated_user_visiting_login_is_redirected_to_dashboard(self):
        self.login()

        response = self.client.get("/login")

        self.assertEqual(302, response.status_code)
        self.assertEqual("/", response.headers["Location"])

    def test_anonymous_user_is_redirected_from_management_pages(self):
        for path in ("/", "/books", "/readers"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(302, response.status_code)
                self.assertIn("/login", response.headers["Location"])

    def test_logout_clears_session_and_returns_to_login(self):
        self.login()

        response = self.client.post("/logout")

        self.assertEqual(302, response.status_code)
        self.assertIn("/login", response.headers["Location"])
        self.assertEqual(302, self.client.get("/books").status_code)

    def test_book_create_update_soft_delete_and_restore(self):
        self.login()
        created = self.client.post(
            "/books/new",
            data={
                "id": "B100",
                "title": "  Sách mới ",
                "author": " Tác giả ",
                "category": " Văn học ",
                "year": "2022",
                "quantity": "3",
            },
        )
        self.assertEqual(302, created.status_code)
        books, _, _ = load_data(self.data_dir)
        added = next(book for book in books if book.id == "B100")
        self.assertEqual("Sách mới", added.title)

        updated = self.client.post(
            "/books/B100/edit",
            data={
                "id": "B100",
                "title": "Tên đã sửa",
                "author": "Tác giả",
                "category": "Văn học",
                "year": "2023",
                "quantity": "4",
            },
        )
        self.assertEqual(302, updated.status_code)
        books, _, _ = load_data(self.data_dir)
        added = next(book for book in books if book.id == "B100")
        self.assertEqual("Tên đã sửa", added.title)

        deleted = self.client.post("/books/B100/delete")
        self.assertEqual(302, deleted.status_code)
        books, _, _ = load_data(self.data_dir)
        added = next(book for book in books if book.id == "B100")
        self.assertTrue(added.is_deleted)
        self.assertEqual(1, len([book for book in books if book.id == "B100"]))

        restored = self.client.post("/books/B100/restore")
        self.assertEqual(302, restored.status_code)
        books, _, _ = load_data(self.data_dir)
        added = next(book for book in books if book.id == "B100")
        self.assertFalse(added.is_deleted)

    def test_reader_create_update_soft_delete_and_restore(self):
        self.login()
        created = self.client.post(
            "/readers/new",
            data={
                "id": "R100",
                "full_name": " Lê Thu ",
                "email": " thu@example.com ",
            },
        )
        self.assertEqual(302, created.status_code)
        _, readers, _ = load_data(self.data_dir)
        added = next(reader for reader in readers if reader.id == "R100")
        self.assertEqual("Lê Thu", added.full_name)

        updated = self.client.post(
            "/readers/R100/edit",
            data={"id": "R100", "full_name": "Lê Thu Hà", "email": "ha@example.com"},
        )
        self.assertEqual(302, updated.status_code)
        _, readers, _ = load_data(self.data_dir)
        added = next(reader for reader in readers if reader.id == "R100")
        self.assertEqual("Lê Thu Hà", added.full_name)

        self.client.post("/readers/R100/delete")
        _, readers, _ = load_data(self.data_dir)
        added = next(reader for reader in readers if reader.id == "R100")
        self.assertTrue(added.is_deleted)
        self.client.post("/readers/R100/restore")
        _, readers, _ = load_data(self.data_dir)
        added = next(reader for reader in readers if reader.id == "R100")
        self.assertFalse(added.is_deleted)

    def test_duplicate_and_malformed_book_forms_do_not_mutate_records(self):
        self.login()
        books_before, _, _ = self.app.extensions["library_data"]
        original_count = len(books_before)

        duplicate = self.client.post(
            "/books/new",
            data={
                "id": "B001",
                "title": "Duplicate",
                "author": "Author",
                "category": "Category",
                "year": "2024",
                "quantity": "1",
            },
        )
        self.assertEqual(200, duplicate.status_code)
        self.assertEqual(original_count, len(books_before))

        malformed = self.client.post(
            "/books/new",
            data={
                "id": "B101",
                "title": "",
                "author": "Author",
                "category": "Category",
                "year": "not-a-year",
                "quantity": "1",
            },
        )
        self.assertEqual(200, malformed.status_code)
        self.assertEqual(original_count, len(books_before))

    def test_create_and_update_persist_across_app_instances(self):
        self.login()
        self.client.post(
            "/books/new",
            data={
                "id": "B102",
                "title": "Persisted title",
                "author": "Writer",
                "category": "Technology",
                "year": "2021",
                "quantity": "2",
            },
        )

        restarted_app = web.create_app(self.data_dir)
        books, _, _ = restarted_app.extensions["library_data"]
        persisted = next(book for book in books if book.id == "B102")
        self.assertEqual("Persisted title", persisted.title)

    def test_book_and_loan_changes_persist_after_soft_delete_and_app_restart(self):
        save_data(
            self.data_dir,
            [Book("B210", "Original title", "Writer", "Category", 2021, 2)],
            [Reader("R210", "Reader", "reader210@example.com")],
            [],
        )
        self.app = web.create_app(self.data_dir)
        self.client = self.app.test_client()
        self.login()

        updated = self.client.post(
            "/books/B210/edit",
            data={
                "id": "B210",
                "title": "Updated title",
                "author": "Writer",
                "category": "Category",
                "year": "2022",
                "quantity": "3",
            },
        )
        self.assertEqual(302, updated.status_code)
        borrowed = self.client.post(
            "/loans/borrow",
            data={"book_id": "B210", "reader_id": "R210"},
        )
        self.assertEqual(302, borrowed.status_code)
        _, _, loans = load_data(self.data_dir)
        returned = self.client.post(f"/loans/{loans[0].id}/return")
        self.assertEqual(302, returned.status_code)
        deleted = self.client.post("/books/B210/delete")
        self.assertEqual(302, deleted.status_code)

        restarted_app = web.create_app(self.data_dir)
        books, _, persisted_loans = restarted_app.extensions["library_data"]
        persisted_book = next(book for book in books if book.id == "B210")

        self.assertEqual("Updated title", persisted_book.title)
        self.assertTrue(persisted_book.is_deleted)
        self.assertIsNotNone(persisted_loans[0].returned_at)

    def test_active_loan_prevents_book_soft_delete(self):
        books, readers, _ = load_data(self.data_dir)
        books.append(Book("B200", "Loaned", "Writer", "Category", 2024, 1))
        readers.append(Reader("R200", "Reader", "reader@example.com"))
        loans = [Loan("L200", "B200", "R200", "2026-01-01", "2026-01-15")]
        save_data(self.data_dir, books, readers, loans)
        self.app = web.create_app(self.data_dir)
        self.client = self.app.test_client()
        self.login()

        response = self.client.post("/books/B200/delete")

        self.assertEqual(200, response.status_code)
        stored_books, _, _ = load_data(self.data_dir)
        loaned_book = next(book for book in stored_books if book.id == "B200")
        self.assertFalse(loaned_book.is_deleted)

    def test_borrow_and_return_routes_persist_a_loan(self):
        self.login()

        borrowed = self.client.post(
            "/loans/borrow",
            data={"book_id": "B001", "reader_id": "R001"},
        )
        self.assertEqual(302, borrowed.status_code)
        _, _, loans = load_data(self.data_dir)
        self.assertEqual(1, len(loans))
        self.assertEqual(
            timedelta(days=14),
            date.fromisoformat(loans[0].due_at)
            - date.fromisoformat(loans[0].borrowed_at),
        )

        returned = self.client.post(f"/loans/{loans[0].id}/return")

        self.assertEqual(302, returned.status_code)
        _, _, persisted_loans = load_data(self.data_dir)
        self.assertEqual(date.today().isoformat(), persisted_loans[0].returned_at)

    def test_dashboard_shows_inventory_availability_and_overdue_loans(self):
        today = date.today()
        books = [Book("B300", "Bìa sách mẫu", "Tác giả", "Văn học", 2024, 3)]
        readers = [Reader("R300", "Độc giả mẫu", "reader@example.com")]
        loans = [
            Loan(
                "L300",
                "B300",
                "R300",
                (today - timedelta(days=16)).isoformat(),
                (today - timedelta(days=2)).isoformat(),
            ),
            Loan(
                "L301",
                "B300",
                "R300",
                today.isoformat(),
                (today + timedelta(days=14)).isoformat(),
            ),
        ]
        save_data(self.data_dir, books, readers, loans)
        self.app = web.create_app(self.data_dir)
        self.client = self.app.test_client()
        self.login()

        response = self.client.get("/")
        content = response.get_data(as_text=True)

        self.assertEqual(200, response.status_code)
        self.assertIn("Tổng quan thư viện", content)
        self.assertIn("Bìa sách mẫu", content)
        self.assertIn("Sách có thể cho mượn", content)
        self.assertIn("Đang quá hạn", content)
        stat_section = content.split('<section class="stat-grid"', 1)[1].split(
            "</section>", 1
        )[0]
        self.assertEqual(
            ["1", "1", "1", "2", "1"],
            re.findall(r'class="stat-value">(\d+)</strong>', stat_section),
        )

    def test_book_list_searches_sorts_and_hides_deleted_records(self):
        books = [
            Book("B301", "Python nâng cao", "An", "Công nghệ", 2025, 1),
            Book("B302", "Algorithms", "Bình", "Công nghệ", 2020, 1),
            Book("B303", "Python đã xóa", "C", "Công nghệ", 2024, 1, True),
        ]
        save_data(self.data_dir, books, [], [])
        self.app = web.create_app(self.data_dir)
        self.client = self.app.test_client()
        self.login()

        searched = self.client.get("/books?q=python")
        searched_content = searched.get_data(as_text=True)
        self.assertIn("Python nâng cao", searched_content)
        self.assertNotIn("Algorithms", searched_content)
        self.assertNotIn("Python đã xóa", searched_content)

        sorted_page = self.client.get("/books?sort_by=title&direction=desc")
        sorted_content = sorted_page.get_data(as_text=True)
        self.assertLess(
            sorted_content.index("Python nâng cao"),
            sorted_content.index("Algorithms"),
        )

        empty_page = self.client.get("/books?q=khong-co-sach")
        self.assertIn("Chưa có sách phù hợp", empty_page.get_data(as_text=True))

    def test_trash_page_lists_deleted_books_and_readers_with_restore_actions(self):
        books = [Book("B401", "Sách lưu trữ", "Tác giả", "Lưu trữ", 2020, 1, True)]
        readers = [Reader("R401", "Độc giả lưu trữ", "old@example.com", True)]
        save_data(self.data_dir, books, readers, [])
        self.app = web.create_app(self.data_dir)
        self.client = self.app.test_client()
        self.login()

        response = self.client.get("/trash")
        content = response.get_data(as_text=True)

        self.assertEqual(200, response.status_code)
        self.assertIn("Sách lưu trữ", content)
        self.assertIn("Độc giả lưu trữ", content)
        self.assertIn("/books/B401/restore", content)
        self.assertIn("/readers/R401/restore", content)


if __name__ == "__main__":
    unittest.main()
