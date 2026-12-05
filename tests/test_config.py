import os
import tempfile
import unittest
from pathlib import Path

import config


class ConfigTests(unittest.TestCase):
    def test_constants_and_data_paths_are_project_root_relative(self):
        project_root = Path(__file__).resolve().parents[1]
        self.assertEqual(config.LOAN_DAYS, 14)
        self.assertEqual(config.MAX_ACTIVE_LOANS, 3)
        self.assertEqual(config.FINE_PER_DAY, 1000)

        expected_paths = {
            "BOOKS_PATH": "books.txt",
            "MEMBERS_PATH": "members.txt",
            "ACCOUNTS_PATH": "accounts.txt",
            "LOANS_PATH": "loans.dat",
        }
        with tempfile.TemporaryDirectory() as working_directory:
            original_directory = os.getcwd()
            try:
                os.chdir(working_directory)
                for setting, filename in expected_paths.items():
                    with self.subTest(setting=setting):
                        path = Path(getattr(config, setting))
                        self.assertTrue(path.is_absolute())
                        self.assertEqual(path, project_root / "data" / filename)
            finally:
                os.chdir(original_directory)


if __name__ == "__main__":
    unittest.main()
