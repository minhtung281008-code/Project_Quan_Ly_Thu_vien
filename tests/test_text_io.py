import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from storage.text_io import backup_corrupt, read_records, write_records


class TextIoTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_read_records_creates_missing_parent_and_file(self):
        path = self.root / "nested" / "books.txt"

        self.assertEqual(read_records(str(path)), [])
        self.assertTrue(path.is_file())

    def test_write_and_read_round_trip_vietnamese_fields(self):
        path = self.root / "books.txt"
        rows = [["B001", "Dế Mèn", "Tô Hoài", "Văn học"]]

        write_records(str(path), rows)

        self.assertEqual(read_records(str(path)), [(1, rows[0])])

    def test_read_records_preserves_original_line_numbers_around_blank_lines(self):
        path = self.root / "books.txt"
        path.write_text("\nB001|Dế Mèn\n \nB002|Python\n", encoding="utf-8")

        self.assertEqual(
            read_records(str(path)),
            [(2, ["B001", "Dế Mèn"]), (4, ["B002", "Python"])],
        )

    def test_read_records_surfaces_invalid_utf8_and_directory_errors(self):
        invalid_path = self.root / "invalid.txt"
        invalid_path.write_bytes(b"\xff")
        directory_path = self.root / "folder"
        directory_path.mkdir()

        with self.assertRaises(UnicodeDecodeError):
            read_records(str(invalid_path))
        with self.assertRaises(OSError):
            read_records(str(directory_path))

    def test_write_records_rejects_delimiters_and_line_breaks(self):
        path = self.root / "books.txt"
        for invalid_value in ("title|author", "line\nbreak", "line\rbreak"):
            with self.subTest(value=invalid_value):
                with self.assertRaises(ValueError):
                    write_records(str(path), [["B001", invalid_value]])

    def test_write_records_rejects_empty_records(self):
        path = str(self.root / "books.txt")
        for row in ([], [""], ["   "]):
            with self.subTest(row=row):
                with self.assertRaises(ValueError):
                    write_records(path, [row])

    def test_atomic_write_failure_keeps_old_file_and_cleans_temporary_file(self):
        path = self.root / "books.txt"
        path.write_text("old|record\n", encoding="utf-8")

        with patch("storage.text_io.os.replace", side_effect=OSError("replace failed")):
            with self.assertRaisesRegex(OSError, "replace failed"):
                write_records(str(path), [["new", "record"]])

        self.assertEqual(path.read_text(encoding="utf-8"), "old|record\n")
        self.assertEqual(list(self.root.iterdir()), [path])

    def test_backup_corrupt_copies_file_and_returns_backup_path(self):
        path = self.root / "books.txt"
        path.write_bytes(b"\xffinvalid data")

        backup_path = backup_corrupt(str(path))

        self.assertEqual(backup_path, str(path) + ".bak")
        self.assertEqual(Path(backup_path).read_bytes(), path.read_bytes())


if __name__ == "__main__":
    unittest.main()
