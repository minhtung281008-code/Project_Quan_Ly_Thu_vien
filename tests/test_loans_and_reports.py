import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from config import FINE_PER_DAY, LOAN_DAYS, MAX_ACTIVE_LOANS
from models import AppState
from services.books_service import add_book, soft_delete_book
from services.loans_service import borrow_book, calculate_fine, return_book, search_loans
from services.members_service import add_member
from services.reports_service import get_library_summary, get_overdue_loans, get_top_borrowed_books
from storage.loans_file import load_loans


class LoansAndReportsTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.books_path = str(Path(self.temp_dir.name) / "books.txt")
        self.members_path = str(Path(self.temp_dir.name) / "members.txt")
        self.loans_path = str(Path(self.temp_dir.name) / "loans.dat")
        self.state = AppState()

        add_book(self.state, "B001", "Sách 1", "TG 1", "CNTT", 2022, 2, self.books_path)
        add_book(self.state, "B002", "Sách 2", "TG 2", "CNTT", 2023, 2, self.books_path)
        add_book(self.state, "B003", "Sách 3", "TG 3", "Văn", 2021, 1, self.books_path)
        add_book(self.state, "B004", "Sách 4", "TG 4", "Sử", 2020, 1, self.books_path)
        add_member(self.state, "M001", "Bạn đọc 1", "0901", self.members_path)
        add_member(self.state, "M002", "Bạn đọc 2", "0902", self.members_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_borrow_return_overdue_fine_and_limits(self):
        borrow_day = date(2026, 11, 1)
        loan1 = borrow_book(
            self.state,
            "B001",
            "M001",
            borrow_date=borrow_day,
            books_path=self.books_path,
            loans_path=self.loans_path,
        )
        self.assertEqual(loan1.due_date, borrow_day + timedelta(days=LOAN_DAYS))
        self.assertEqual(self.state.books[0].available, 1)

        borrow_book(self.state, "B002", "M001", borrow_date=borrow_day, books_path=self.books_path, loans_path=self.loans_path)
        borrow_book(self.state, "B003", "M001", borrow_date=borrow_day, books_path=self.books_path, loans_path=self.loans_path)

        # Exceeding MAX_ACTIVE_LOANS (3) is rejected
        with self.assertRaises(ValueError):
            borrow_book(self.state, "B004", "M001", borrow_date=borrow_day, books_path=self.books_path, loans_path=self.loans_path)

        # Out-of-stock book B003 cannot be borrowed by M002
        with self.assertRaises(ValueError):
            borrow_book(self.state, "B003", "M002", borrow_date=borrow_day, books_path=self.books_path, loans_path=self.loans_path)

        # Soft-deleted book cannot be borrowed
        soft_delete_book(self.state, "B004", self.books_path)
        with self.assertRaises(ValueError):
            borrow_book(self.state, "B004", "M002", borrow_date=borrow_day, books_path=self.books_path, loans_path=self.loans_path)

        # Return 3 days late -> fine = 3 * FINE_PER_DAY
        return_day = loan1.due_date + timedelta(days=3)
        returned_loan, fine = return_book(
            self.state,
            loan1.loan_id,
            return_date=return_day,
            books_path=self.books_path,
            loans_path=self.loans_path,
        )
        self.assertEqual(returned_loan.return_date, return_day)
        self.assertEqual(fine, 3 * FINE_PER_DAY)
        self.assertEqual(self.state.books[0].available, 2)

        # Cannot return the same loan twice
        with self.assertRaises(ValueError):
            return_book(
                self.state,
                loan1.loan_id,
                return_date=return_day,
                books_path=self.books_path,
                loans_path=self.loans_path,
            )

        # Reload loans from disk
        loaded_loans, warnings = load_loans(self.loans_path)
        self.assertEqual(warnings, [])
        self.assertEqual(len(loaded_loans), MAX_ACTIVE_LOANS)

    def test_corrupt_loans_file_is_backed_up_and_warns(self):
        Path(self.loans_path).write_bytes(b"not-a-valid-pickle")
        loans, warnings = load_loans(self.loans_path)
        self.assertEqual(loans, [])
        self.assertEqual(len(warnings), 1)
        self.assertTrue(Path(self.loans_path + ".bak").exists())

    def test_reports_overdue_summary_and_top_books(self):
        d1 = date(2026, 11, 1)
        l1 = borrow_book(self.state, "B001", "M001", borrow_date=d1, books_path=self.books_path, loans_path=self.loans_path)
        l2 = borrow_book(self.state, "B001", "M002", borrow_date=d1, books_path=self.books_path, loans_path=self.loans_path)
        return_book(self.state, l1.loan_id, return_date=l1.due_date, books_path=self.books_path, loans_path=self.loans_path)

        check_day = l2.due_date + timedelta(days=5)
        overdue = get_overdue_loans(self.state, as_of=check_day)
        self.assertEqual(len(overdue), 1)
        self.assertEqual(overdue[0][0].loan_id, l2.loan_id)
        self.assertEqual(overdue[0][1], 5)
        self.assertEqual(overdue[0][2], 5 * FINE_PER_DAY)

        summary = get_library_summary(self.state, as_of=check_day)
        self.assertEqual(summary["active_books"], 4)
        self.assertEqual(summary["active_loans"], 1)
        self.assertEqual(summary["overdue_loans"], 1)
        self.assertEqual(summary["returned_loans"], 1)
        self.assertEqual(summary["total_unpaid_fines"], 5 * FINE_PER_DAY)
        self.assertEqual(calculate_fine(l1), 0)

        top = get_top_borrowed_books(self.state)
        self.assertEqual(top[0], ("B001", "Sách 1", 2))
        self.assertEqual(len(search_loans(self.state, status="overdue", as_of=check_day)), 1)


if __name__ == "__main__":
    unittest.main()
