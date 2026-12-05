import tempfile
import unittest
from pathlib import Path

from library.models import Book, Loan, Reader
from library.storage import DataFileError, load_data, save_data


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.data_dir = Path(tempfile.mkdtemp())
        self.books = [
            Book("B001", "Dế Mèn Phiêu Lưu Ký", "Tô Hoài", "Văn học", 1941, 3),
            Book("B002", "Python cơ bản", "Nguyễn An", "Công nghệ", 2024, 1, True),
        ]
        self.readers = [Reader("R001", "Lê Minh", "minh@example.com", True)]
        self.loans = [
            Loan("L001", "B001", "R001", "2026-01-01", "2026-01-15", "2026-01-17")
        ]

    def tearDown(self):
        for path in self.data_dir.iterdir():
            path.unlink()
        self.data_dir.rmdir()

    def test_saves_and_loads_text_and_binary_data_without_losing_record_state(self):
        save_data(self.data_dir, self.books, self.readers, self.loans)

        self.assertEqual((self.books, self.readers, self.loans), load_data(self.data_dir))
        self.assertTrue((self.data_dir / "library.txt").is_file())
        self.assertTrue((self.data_dir / "library.dat").is_file())

    def test_recovers_from_binary_when_text_file_is_missing(self):
        save_data(self.data_dir, self.books, self.readers, self.loans)
        (self.data_dir / "library.txt").unlink()

        self.assertEqual((self.books, self.readers, self.loans), load_data(self.data_dir))

    def test_recreates_missing_binary_file_from_text(self):
        save_data(self.data_dir, self.books, self.readers, self.loans)
        (self.data_dir / "library.dat").unlink()

        self.assertEqual((self.books, self.readers, self.loans), load_data(self.data_dir))
        self.assertTrue((self.data_dir / "library.dat").is_file())

    def test_seeds_and_persists_both_formats_when_files_are_absent(self):
        books, readers, loans = load_data(self.data_dir)

        self.assertTrue(books)
        self.assertTrue(readers)
        self.assertEqual([], loans)
        self.assertTrue((self.data_dir / "library.txt").is_file())
        self.assertTrue((self.data_dir / "library.dat").is_file())

    def test_rejects_malformed_text_even_when_binary_backup_is_valid(self):
        save_data(self.data_dir, self.books, self.readers, self.loans)
        (self.data_dir / "library.txt").write_text("{broken", encoding="utf-8")

        with self.assertRaisesRegex(DataFileError, "library.txt"):
            load_data(self.data_dir)

    def test_reports_error_when_both_existing_files_are_unreadable(self):
        (self.data_dir / "library.txt").write_text("{broken", encoding="utf-8")
        (self.data_dir / "library.dat").write_bytes(b"not a pickle")

        with self.assertRaises(DataFileError):
            load_data(self.data_dir)


if __name__ == "__main__":
    unittest.main()
