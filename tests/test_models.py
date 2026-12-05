import unittest
from datetime import date

from models import Account, AppState, Book, Loan, Member


class ModelTests(unittest.TestCase):
    def test_book_and_member_defaults_and_value_equality(self):
        book = Book("B001", "Dế Mèn", "Tô Hoài", "Văn học", 1941, 2, 1)
        member = Member("M001", "An", "an@example.com")

        self.assertEqual(book, Book("B001", "Dế Mèn", "Tô Hoài", "Văn học", 1941, 2, 1))
        self.assertEqual(book.is_deleted, 0)
        self.assertEqual(member, Member("M001", "An", "an@example.com"))
        self.assertEqual(member.is_deleted, 0)

    def test_loan_account_and_app_state_defaults(self):
        loan = Loan("L001", "B001", "M001", date(2026, 1, 1), date(2026, 1, 15))
        account = Account("admin", "encoded-hash")

        self.assertIsNone(loan.return_date)
        self.assertEqual(loan, Loan("L001", "B001", "M001", date(2026, 1, 1), date(2026, 1, 15)))
        self.assertEqual(account, Account("admin", "encoded-hash"))

        first_state = AppState()
        second_state = AppState()
        first_state.books.append(Book("B001", "Dế Mèn", "Tô Hoài", "Văn học", 1941, 2, 2))
        self.assertEqual(first_state.members, [])
        self.assertEqual(first_state.loans, [])
        self.assertEqual(first_state.accounts, [])
        self.assertEqual(second_state.books, [])


if __name__ == "__main__":
    unittest.main()
