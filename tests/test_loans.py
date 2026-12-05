import unittest
from datetime import date

from library.models import Book, Loan, Reader
from library.services import (
    borrow_book,
    is_overdue,
    late_days,
    late_fee,
    return_book,
)


class LoanServiceTests(unittest.TestCase):
    def setUp(self):
        self.books = [
            Book("B001", "Python", "An", "Code", 2024, 1),
            Book("B002", "Deleted", "Bình", "Code", 2020, 1, True),
        ]
        self.readers = [
            Reader("R001", "Nguyễn An", "an@example.com"),
            Reader("R002", "Deleted Reader", "deleted@example.com", True),
        ]
        self.loans = []

    def test_borrow_sets_a_fourteen_day_due_date(self):
        loan = borrow_book(
            self.books,
            self.readers,
            self.loans,
            "B001",
            "R001",
            today=date(2026, 1, 1),
        )

        self.assertEqual("2026-01-01", loan.borrowed_at)
        self.assertEqual("2026-01-15", loan.due_at)
        self.assertIsNone(loan.returned_at)
        self.assertEqual([loan], self.loans)

    def test_borrow_rejects_deleted_books_and_readers(self):
        with self.assertRaises(ValueError):
            borrow_book(
                self.books,
                self.readers,
                self.loans,
                "B002",
                "R001",
                today=date(2026, 1, 1),
            )

        with self.assertRaises(ValueError):
            borrow_book(
                self.books,
                self.readers,
                self.loans,
                "B001",
                "R002",
                today=date(2026, 1, 1),
            )

        self.assertEqual([], self.loans)

    def test_borrow_rejects_when_all_copies_are_already_out(self):
        self.loans.append(
            Loan("L001", "B001", "R001", "2026-01-01", "2026-01-15")
        )

        with self.assertRaises(ValueError):
            borrow_book(
                self.books,
                self.readers,
                self.loans,
                "B001",
                "R001",
                today=date(2026, 1, 2),
            )

        self.assertEqual(1, len(self.loans))

    def test_return_records_the_return_date(self):
        loan = Loan("L001", "B001", "R001", "2026-01-01", "2026-01-15")
        self.loans.append(loan)

        returned = return_book(self.loans, "L001", today=date(2026, 1, 17))

        self.assertIs(loan, returned)
        self.assertEqual("2026-01-17", loan.returned_at)

    def test_return_rejects_a_loan_that_was_already_returned(self):
        self.loans.append(
            Loan("L001", "B001", "R001", "2026-01-01", "2026-01-15", "2026-01-14")
        )

        with self.assertRaises(ValueError):
            return_book(self.loans, "L001", today=date(2026, 1, 17))

    def test_late_days_uses_return_date_and_never_goes_below_zero(self):
        active = Loan("L001", "B001", "R001", "2026-01-01", "2026-01-15")
        returned = Loan(
            "L002", "B001", "R001", "2026-01-01", "2026-01-15", "2026-01-17"
        )

        self.assertEqual(0, late_days(active, as_of=date(2026, 1, 15)))
        self.assertEqual(2, late_days(active, as_of=date(2026, 1, 17)))
        self.assertEqual(2, late_days(returned, as_of=date(2026, 1, 25)))

    def test_late_fee_is_five_thousand_vnd_per_late_day(self):
        returned_late = Loan(
            "L001", "B001", "R001", "2026-01-01", "2026-01-15", "2026-01-17"
        )

        self.assertEqual(10000, late_fee(returned_late, as_of=date(2026, 1, 25)))

    def test_returned_late_loan_keeps_its_fee_but_is_not_overdue(self):
        active = Loan("L001", "B001", "R001", "2026-01-01", "2026-01-15")
        returned = Loan(
            "L002", "B001", "R001", "2026-01-01", "2026-01-15", "2026-01-17"
        )

        self.assertTrue(is_overdue(active, as_of=date(2026, 1, 17)))
        self.assertFalse(is_overdue(active, as_of=date(2026, 1, 15)))
        self.assertFalse(is_overdue(returned, as_of=date(2026, 1, 25)))
        self.assertEqual(10000, late_fee(returned, as_of=date(2026, 1, 25)))


if __name__ == "__main__":
    unittest.main()
